#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pip_ru_fix.py — nastroyka pip na Arch Linux bez oshibki
"error: externally-managed-environment".

Chto delaet:
  - stavit python-pip i python-pipx cherez pacman (esli ih net);
  - po flegu --system-allowed propisyvaet break-system-packages
    v ~/.config/pip/pip.conf (otklyuchaet blokirovku PEP 668);
  - sozdayot ~/bin/mkvenv — udobnyy pomoshchnik dlya sozdaniya
    virtual'nyh okruzheniy v ~/venvs/<imya>;
  - umeet sozdat' okruzhenie srazu: --venv imya.

Zashchita i udobstvo:
  - --dry-run : pokazat' plan, nichego ne menya;
  - --check   : diagnostika tekushchego sostoyaniya;
  - blok v .zshrc pomechaetsya markerami i ne dubliruetsya;
  - zapusk pod root blokiruetsya (sudo skript vyzyvaet sam);
  - b'ekapy izmenyaemyh faylov v ~/.config/pip_ru_fix/backups (poslednie 5).
"""

import argparse
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
BACKUP_DIR = HOME / ".config" / "pip_ru_fix" / "backups"
PIP_CONF = HOME / ".config" / "pip" / "pip.conf"
ZSHRC = HOME / ".zshrc"
VENV_HELPER = HOME / "bin" / "mkvenv"
ZSHRC_BEGIN = "# >>> pip_ru_fix >>>"
ZSHRC_END = "# <<< pip_ru_fix <<<"

PACKAGES = ["python-pip", "python-pipx"]

MKVENV = """#!/bin/bash
# mkvenv — sozdayot venv v ~/venvs/<imya> i aktiviruet ego
# Ispol'zovanie: mkvenv <imya> [dop. pakety...]
set -e
NAME="$1"; shift || true
if [ -z "$NAME" ]; then
    echo "Ispol'zovanie: mkvenv <imya> [dop. pakety...]"
    exit 1
fi
DIR="$HOME/venvs/$NAME"
if [ ! -d "$DIR" ]; then
    python -m venv "$DIR"
    echo "[+] Sozdano okruzhenie: $DIR"
fi
# shellcheck disable=SC1091
source "$DIR/bin/activate"
echo "[+] Okruzhenie '$NAME' aktivirovano"
if [ $# -gt 0 ]; then
    pip install --upgrade pip >/dev/null
    pip install "$@"
fi
echo "    Vyhod iz okruzheniya: deactivate"
"""

ZSH_BLOCK_INNER = """# Pomoshchnik venv: mkvenv <imya> — sozdat'/aktivirovat' okruzhenie
[ -d "$HOME/bin" ] && export PATH="$HOME/bin:$PATH"""
ZSH_BLOCK = ZSHRC_BEGIN + "\n" + ZSH_BLOCK_INNER + "\n" + ZSHRC_END + "\n"


def run(cmd, capture=False):
    try:
        if capture:
            return subprocess.run(cmd, text=True, capture_output=True,
                                  check=False).returncode
        return subprocess.run(cmd, check=False).returncode
    except FileNotFoundError:
        return 127


def is_root():
    return os.geteuid() == 0


def sudo(cmd):
    run(["sudo"] + cmd)


def backup_file(path: Path):
    if not path.exists():
        return None
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dst = BACKUP_DIR / f"{path.name}.bak.{ts}"
    shutil.copy2(path, dst)
    keep = sorted(BACKUP_DIR.glob(f"{path.name}.bak.*"))
    for old in keep[:-5]:
        old.unlink(missing_ok=True)
    return dst


def installed(pkg):
    return run(["pacman", "-Q", pkg], capture=True) == 0


def check():
    print("=== Diagnostika pip na Arch ===")
    print("[1] Pakety:")
    print("    python-pip: " + ("est'" if installed("python-pip") else "net"))
    print("    python-pipx: " + ("est'" if installed("python-pipx") else "net"))

    print("[2] Zashchita PEP 668 (externally-managed-environment):")
    pep_files = sorted(Path("/usr/lib").glob("python3.*/EXTERNALLY-MANAGED"))
    if pep_files:
        print(f"    zashchita rabotaet ({pep_files[0]})")
    else:
        print("    zashchita ne naydena (vozmozhno, uzhe otklyuchena)")

    print("[3] pip.conf:")
    if PIP_CONF.exists():
        text = PIP_CONF.read_text()
        if "break-system-packages" in text:
            print("    break-system-packages: vklyuchen (pip stavit vsyudu)")
        else:
            print("    pip.conf est', break-system-packages net")
    else:
        print("    net — pip budet blokirovat' ustanovku v sistemu")

    print("[4] Pomoshchnik mkvenv:")
    if VENV_HELPER.exists():
        print(f"    est': {VENV_HELPER}")
    else:
        print("    net — sozdayotsya skriptom po umolchaniyu")

    print("[5] Bystro:")
    print("    rabochiy put': venv cherez mkvenv, utility cherez pipx")
    print("    razreshit' pip v sistemu: python3 pip_ru_fix.py --system-allowed")


def write_pip_conf():
    PIP_CONF.parent.mkdir(parents=True, exist_ok=True)
    backup_file(PIP_CONF)
    if PIP_CONF.exists():
        lines = PIP_CONF.read_text().splitlines()
        if not lines or lines[0].strip() != "[global]":
            lines.insert(0, "[global]")
        lines = [ln for ln in lines if "break-system-packages" not in ln]
        lines.append("break-system-packages = true")
        content = "\n".join(lines) + "\n"
    else:
        content = "[global]\nbreak-system-packages = true\n"
    PIP_CONF.write_text(content)


def write_venv_helper():
    VENV_HELPER.parent.mkdir(parents=True, exist_ok=True)
    VENV_HELPER.write_text(MKVENV)
    run(["chmod", "+x", str(VENV_HELPER)])


def patch_zshrc():
    if not ZSHRC.exists():
        ZSHRC.write_text(ZSH_BLOCK)
        return
    text = ZSHRC.read_text()
    if ZSHRC_BEGIN in text and ZSHRC_END in text:
        before, rest = text.split(ZSHRC_BEGIN, 1)
        _, after = rest.split(ZSHRC_END, 1)
        text = before + ZSH_BLOCK.rstrip("\n") + "\n" + after
    else:
        text = text.rstrip("\n") + "\n\n" + ZSH_BLOCK
    backup_file(ZSHRC)
    ZSHRC.write_text(text)


def main():
    ap = argparse.ArgumentParser(
        description="Nastroyka pip na Arch bez externally-managed-environment"
    )
    ap.add_argument("--dry-run", action="store_true", help="tol'ko pokazat' plan")
    ap.add_argument("--check", action="store_true", help="diagnostika sostoyaniya")
    ap.add_argument("--system-allowed", action="store_true",
                    help="razreshit' pip stavit' pakety v sistemu "
                         "(break-system-packages v pip.conf)")
    ap.add_argument("--no-venv-helper", action="store_true",
                    help="ne sozdat' pomoshchnik ~/bin/mkvenv")
    ap.add_argument("--venv", metavar="NAME",
                    help="srazu sozdat' i aktivirovat' venv NAME")
    args = ap.parse_args()

    if args.check:
        check()
        return
    if is_root():
        print("[!] Zapusk pod root zapreshchen: sudo skript vysovet sam.")
        sys.exit(1)

    plan = []
    missing = [p for p in PACKAGES if not installed(p)]
    if missing:
        plan.append("ustanovit' pakety: " + ", ".join(missing))
    else:
        plan.append("pakety python-pip/python-pipx uzhe stoyat — propustit'")

    if args.system_allowed:
        plan.append("vklyuchit' break-system-packages v ~/.config/pip/pip.conf")
    if not args.no_venv_helper:
        plan.append("sozdat' ~/bin/mkvenv i blok PATH v ~/.zshrc")
    if args.venv:
        plan.append(f"sozdat' venv '{args.venv}' v ~/venvs/")

    print("=== Plan ===")
    for step in plan:
        print("  -", step)
    if args.dry_run:
        print("=== Dry-run: nichego ne izmeneno ===")
        return

    print("=== Rabota ===")
    if missing:
        print(f"[*] Ustanovka paketov cherez pacman: {', '.join(missing)}")
        sudo(["pacman", "-S", "--needed", "--noconfirm"] + missing)
    else:
        print("[+] Pakety ustanovleny raneye — propusk")

    if args.system_allowed:
        print("[*] Vklyuchenie break-system-packages")
        write_pip_conf()
        print("[+] ~/.config/pip/pip.conf zapisan (b'ekap sohranyon)")

    if not args.no_venv_helper:
        print("[*] Sozdanie ~/bin/mkvenv i bloka v ~/.zshrc")
        write_venv_helper()
        patch_zshrc()
        print("[+] mkvenv gotov, .zshrc obnovlen (b'ekap sohranyon)")

    if args.venv:
        print(f"[*] Sozdanie venv '{args.venv}'")
        vdir = HOME / "venvs" / args.venv
        if not vdir.exists():
            run(["python3", "-m", "venv", str(vdir)])
        print(f"[+] Okruzhenie: source {vdir}/bin/activate")

    print("=== Gotovo ===")
    print("Proverka seychas:")
    print("  mkvenv test && pip install requests && python -c 'import requests'")
    print("Pip v sisteme (bez okruzheniya) vse eshche blokiruetsya PEP 668 — eto norm.")
    print("Chtoby razreshit': python3 pip_ru_fix.py --system-allowed")


if __name__ == "__main__":
    main()
