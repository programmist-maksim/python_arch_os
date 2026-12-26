#!/usr/bin/env python3
"""fix_ksp_wine.py — чинит ошибку "Cannot Import isskin.dll" у установщика KSP под Wine.

Ошибка приходит от установщиков Inno Setup с обложкой ISSkin: им не хватает
старых библиотек Visual C++ 6 / MFC, которых в свежем префиксе Wine нет.
Скрипт ставит их через winetricks, а если установщик всё равно отказывается
работать — распаковывает его напрямую через innoextract, минуя Inno Setup.

Использование:
    ./fix_ksp_wine.py fix                 -- починить префикс (vcrun6sp6 + mfc42)
    ./fix_ksp_wine.py fix -p ~/Games/ksp  -- тот же fix с явным префиксом
    ./fix_ksp_wine.py extract setup_ksp.exe -- распаковать установщик без запуска
    ./fix_ksp_wine.py run                 -- запустить KSP_x64.exe из префикса
"""

import argparse
import os
import shutil
import subprocess
import sys

# ---------------------------------------------------------------- оформление
class Log:
    """Цветной вывод в духе pacman."""
    G, Y, R, B, N = "\033[32m", "\033[33m", "\033[31m", "\033[1m", "\033[0m"

    @staticmethod
    def step(msg):
        print(f"{Log.G}==>{Log.N} {Log.B}{msg}{Log.N}")

    @staticmethod
    def ok(msg):
        print(f"{Log.G}[ok]{Log.N} {msg}")

    @staticmethod
    def warn(msg):
        print(f"{Log.Y}[!!]{Log.N} {msg}")

    @staticmethod
    def fail(msg):
        print(f"{Log.R}[xx]{Log.N} {msg}", file=sys.stderr)


# ---------------------------------------------------------------- проверки
def require_no_root():
    if os.geteuid() == 0:
        Log.fail("Запусти без sudo и не под root — winetricks от root портит префикс.")
        sys.exit(1)


def require_tool(name):
    if shutil.which(name) is None:
        Log.fail(f"Не найден {name}. Установи: sudo pacman -S {name}")
        sys.exit(1)


def resolve_prefix(args_prefix):
    p = os.path.expanduser(args_prefix or os.path.join("~", "Games", "ksp"))
    if not os.path.isdir(p):
        Log.fail(f"Префикс {p} не существует. Сначала создай его: WINEPREFIX={p} winecfg -v win10")
        sys.exit(1)
    return p


def wine_env(prefix):
    env = dict(os.environ)
    env["WINEPREFIX"] = prefix
    return env


# ---------------------------------------------------------------- подкоманды
def run_cmd(cmd, env=None, quiet=False):
    Log.step(" ".join(cmd))
    try:
        subprocess.run(cmd, env=env, check=True,
                       stdout=subprocess.DEVNULL if quiet else None)
        return True
    except subprocess.CalledProcessError as e:
        Log.fail(f"Команда завершилась с кодом {e.returncode}")
        return False


def cmd_fix(args):
    require_no_root()
    require_tool("winetricks")
    prefix = resolve_prefix(args.prefix)
    env = wine_env(prefix)

    # Могут быть заняты процессы wine от прошлого запуска установщика.
    Log.step("Останавливаю зависшие процессы wine (wineserver -k)")
    subprocess.run(["wineserver", "-k"], env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for component in args.components:
        Log.step(f"Ставлю {component} в префикс {prefix}")
        if run_cmd(["winetricks", "-q", "--force", component], env=env):
            Log.ok(f"{component} установлен")
        else:
            Log.warn(f"{component} не поставился — см. вывод выше")
            return 1

    Log.ok("Префикс починен. Запускай установщик KSP заново:")
    print(f"    WINEPREFIX={prefix} wine <путь>/setup_kerbal_space_program.exe")
    return 0


def cmd_extract(args):
    require_no_root()
    require_tool("innoextract")
    installer = os.path.expanduser(args.installer)
    if not os.path.isfile(installer):
        Log.fail(f"Файл не найден: {installer}")
        return 1
    prefix = resolve_prefix(args.prefix)
    outdir = os.path.join(prefix, "drive_c", "Games", "KSP")
    os.makedirs(outdir, exist_ok=True)

    Log.step(f"Распаковываю {os.path.basename(installer)} в {outdir}")
    if not run_cmd(["innoextract", installer, "-d", outdir]):
        return 1
    Log.ok("Готово. Установщик больше не нужен, запускай игру:")
    print(f"    cd {outdir} && WINEPREFIX={prefix} gamemoderun wine KSP_x64.exe")
    return 0


def cmd_run(args):
    require_no_root()
    prefix = resolve_prefix(args.prefix)
    env = wine_env(prefix)
    gamedir = os.path.join(prefix, "drive_c", "Games", "KSP")
    if not os.path.isdir(gamedir):
        Log.fail(f"Папка игры не найдена: {gamedir}")
        return 1
    exe = args.exe or "KSP_x64.exe"
    cmd = ["gamemoderun", "wine", exe] if shutil.which("gamemoderun") else ["wine", exe]
    return run_cmd(cmd, env=env)


def main():
    ap = argparse.ArgumentParser(
        description="Чинит ошибку isskin.dll у установщика KSP под Wine.")
    ap.add_argument("-p", "--prefix", help="путь к WINEPREFIX (по умолчанию ~/Games/ksp)")
    sub = ap.add_subparsers(dest="command", required=True)

    p_fix = sub.add_parser("fix", help="поставить vcrun6sp6 и mfc42 в префикс")
    p_fix.add_argument("--components", nargs="*", default=["vcrun6sp6", "mfc42"],
                       help="список компонентов winetricks (по умолчанию vcrun6sp6 mfc42)")
    p_fix.set_defaults(func=cmd_fix)

    p_ext = sub.add_parser("extract", help="распаковать установщик через innoextract")
    p_ext.add_argument("installer", help="путь к setup-файлу (.exe)")
    p_ext.set_defaults(func=cmd_extract)

    p_run = sub.add_parser("run", help="запустить KSP из префикса")
    p_run.add_argument("--exe", help="имя exe (по умолчанию KSP_x64.exe)")
    p_run.set_defaults(func=cmd_run)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        Log.warn("Прервано пользователем")
        sys.exit(130)
