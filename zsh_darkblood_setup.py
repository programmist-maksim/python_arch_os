#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
zsh_darkblood_setup.py — настройка zsh + Oh My Zsh + темы darkblood
сразу для текущего пользователя И для root.

Что делает:
  * ставит zsh, git, curl (pacman);
  * ставит Oh My Zsh в $HOME пользователя и в /root;
  * включает тему darkblood (или любую другую / по URL) в обоих .zshrc;
  * ставит плагины zsh-autosuggestions и zsh-syntax-highlighting для обоих;
    подсветка синтаксиса всегда подключается последней (требование плагина);
  * меняет оболочку на zsh и для пользователя, и для root (с проверкой /etc/shells);
  * красит профиль gnome-terminal: чисто чёрный фон, светлый текст,
    палитра в духе Darkblood. Прежние настройки профиля бэкапятся;
  * идемпотентно: повторный запуск ничего не ломает; всё правится с бэкапами;
  * поддерживает темы по ссылке: файл .zsh-theme или git-репозиторий.

Запускать ПОД ОБЫЧНЫМ ПОЛЬЗОВАТЕЛЕМ: для root-части скрипт сам вызывает sudo
(пароль спросит sudo, не скрипт). Под root запускать не нужно и запрещено.

Использование:
  python3 zsh_darkblood_setup.py --dry-run
  python3 zsh_darkblood_setup.py
  python3 zsh_darkblood_setup.py --theme agnoster
  python3 zsh_darkblood_setup.py --theme-url https://github.com/user/my-zsh-theme
  python3 zsh_darkblood_setup.py --check
  python3 zsh_darkblood_setup.py --restore-terminal
  python3 zsh_darkblood_setup.py --no-terminal   # не трогать gnome-terminal
  python3 zsh_darkblood_setup.py --no-chsh       # не менять оболочку (ни у кого)
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

# ---------------------------------------------------------------------------
# Константы
# ---------------------------------------------------------------------------

OMZ_REPO = "https://github.com/ohmyzsh/ohmyzsh.git"
PLUGIN_REPOS = {
    "zsh-autosuggestions": "https://github.com/zsh-users/zsh-autosuggestions.git",
    "zsh-syntax-highlighting": "https://github.com/zsh-users/zsh-syntax-highlighting.git",
}
SYNTAX_PLUGIN = "zsh-syntax-highlighting"   # всегда последним в plugins=()
DEFAULT_THEME = "darkblood"

# Палитра в духе Darkblood (подобрана по скриншоту).
# Не понравится оттенок — правьте значения и перезапустите скрипт: профиль обновится.
DARKBLOOD_PALETTE = [
    "#000000",  # 0  black
    "#ff2a2a",  # 1  red     — акцент темы: скобки prompt, ошибки
    "#2ad94a",  # 2  green   — git, исполняемые файлы, валидные команды
    "#e6c445",  # 3  yellow
    "#3b7ff0",  # 4  blue    — каталоги .git, ссылки
    "#c663d1",  # 5  magenta
    "#38d4c9",  # 6  cyan
    "#d9d9d9",  # 7  white   — основной текст
    "#555555",  # 8  bright black — подсказки autosuggestions
    "#ff6b6b",  # 9  bright red
    "#7dff7d",  # 10 bright green
    "#ffe38a",  # 11 bright yellow
    "#6ba3ff",  # 12 bright blue
    "#e08ce6",  # 13 bright magenta
    "#7ce6de",  # 14 bright cyan
    "#ffffff",  # 15 bright white
]

BACKUP_KEEP = 5

# ---------------------------------------------------------------------------
# Вывод
# ---------------------------------------------------------------------------

RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[1;36m"
GREEN = "\033[1;32m"
YELLOW = "\033[1;33m"
RED = "\033[1;31m"
DIM = "\033[2m"


def info(msg): print(f"{CYAN}==>{RESET} {msg}")
def ok(msg): print(f"{GREEN} OK{RESET} {msg}")
def warn(msg): print(f"{YELLOW} ! {msg}{RESET}")
def fail(msg): print(f"{RED} X {msg}{RESET}")
def step(msg): print(f"\n{BOLD}{msg}{RESET}")


def die(msg, code=1):
    fail(msg)
    sys.exit(code)


# ---------------------------------------------------------------------------
# Помощники
# ---------------------------------------------------------------------------

class Setup:
    def __init__(self, dry=False):
        self.dry = dry
        self.home = Path.home()
        self.user = os.environ.get("USER", self.home.name) or self.home.name
        self.workdir = self.home / ".cache" / "zsh_darkblood_setup"
        self.backup_dir = self.home / ".config" / "zsh_darkblood" / "backups"
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    # ---- команды ----

    def run(self, cmd, desc=None, input_text=None, quiet=False, check=False, as_sudo=False):
        """Выполнить команду. В dry-run только напечатать план."""
        real_cmd = (["sudo"] + list(cmd)) if as_sudo else list(cmd)
        label = desc or " ".join(str(c) for c in real_cmd)
        if self.dry:
            info(f"[dry-run] {label}")
            return ""
        if not quiet:
            info(label)
        proc = subprocess.run(
            real_cmd, input=input_text, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if proc.returncode != 0:
            warn(f"команда вернула код {proc.returncode}: "
                 f"{(proc.stderr or proc.stdout).strip()[:300]}")
            if check:
                sys.exit(proc.returncode)
        return proc.stdout

    def sudo_write_file(self, path: Path, content: str):
        """Записать файл в системный путь (например, /root/.zshrc) через sudo."""
        if self.dry:
            info(f"[dry-run] запись {path}")
            return
        tmp = self.workdir / f".tmp_{int(time.time() * 1000)}_{path.name}"
        tmp.write_text(content, encoding="utf-8")
        self.run(["install", "-D", "-m", "644", str(tmp), str(path)],
                 desc=f"запись {path}", as_sudo=True)
        tmp.unlink(missing_ok=True)

    def sudo_read_file(self, path: Path) -> str:
        """Прочитать системный файл через sudo; при ошибке вернуть пустую строку."""
        out = self.run(["cat", str(path)], as_sudo=True, quiet=True)
        return out or ""

    # ---- бэкапы ----

    def backup(self, path: Path):
        if not path.exists():
            return
        stamp = time.strftime("%Y%m%d-%H%M%S")
        dest = self.backup_dir / f"{path.name}.bak-{stamp}"
        if self.dry:
            info(f"[dry-run] бэкап {path} -> {dest}")
            return
        shutil.copy2(path, dest)
        self.prune_backups(path.name)
        ok(f"бэкап: {dest}")

    def prune_backups(self, prefix):
        pattern = f"{prefix}.bak-*"
        files = sorted(self.backup_dir.glob(pattern))
        for old in files[:-BACKUP_KEEP]:
            old.unlink(missing_ok=True)

    # ---- проверки окружения ----

    def which(self, name):
        return shutil.which(name)

    def current_shell(self, user, as_sudo=False):
        out = self.run(["getent", "passwd", user], quiet=True)
        if not out:
            return ""
        return out.rstrip("\n").split(":")[-1]

    def ensure_in_shells(self, zsh_path):
        shells = Path("/etc/shells")
        content = self.sudo_read_file(shells)
        lines = [l.strip() for l in (content or "").splitlines() if l.strip()]
        changed = False
        for cand in {zsh_path, "/bin/zsh", "/usr/bin/zsh"}:
            if cand and cand not in lines:
                lines.append(cand)
                changed = True
        if changed:
            self.sudo_write_file(shells, "\n".join(lines) + "\n")
            ok("zsh добавлен в /etc/shells")
        else:
            ok("zsh уже есть в /etc/shells")

    # ---- pacman ----

    def ensure_packages(self):
        step("[1/6] Пакеты: zsh, git, curl")
        missing = [p for p in ("zsh", "git", "curl") if not self.which(p)]
        if not missing:
            ok("все пакеты уже установлены")
            return
        self.run(["pacman", "-S", "--needed", "--noconfirm", *missing],
                 desc=f"pacman -S --needed {' '.join(missing)}", as_sudo=True, check=True)

    # ---- Oh My Zsh ----

    def install_omz(self, home: Path, as_sudo=False):
        omz = home / ".oh-my-zsh"
        if omz.joinpath("ohmyzsh.sh").exists():
            ok(f"Oh My Zsh уже установлен: {omz} ({'root' if as_sudo else 'пользователь'})")
            return
        self.run(["git", "clone", "--depth=1", OMZ_REPO, str(omz)],
                 desc=f"клон Oh My Zsh -> {omz}", as_sudo=as_sudo, check=True)

    # ---- .zshrc ----

    def _read_rc(self, home: Path, as_sudo: bool) -> str:
        rc = home / ".zshrc"
        if as_sudo:
            return self.sudo_read_file(rc)
        return rc.read_text(encoding="utf-8") if rc.exists() else ""

    def _write_rc(self, home: Path, content: str, as_sudo: bool):
        rc = home / ".zshrc"
        if as_sudo:
            self.sudo_write_file(rc, content)
        else:
            rc.write_text(content, encoding="utf-8")

    def configure_zshrc(self, home: Path, theme_name: str, as_sudo=False):
        who = "root" if as_sudo else "пользователь"
        rc = home / ".zshrc"
        template = home / ".oh-my-zsh" / "templates" / "zshrc.zsh-template"
        content = self._read_rc(home, as_sudo)
        if not content:
            if template.exists():
                content = template.read_text(encoding="utf-8")
            elif not as_sudo:
                die(f"не найден ни {rc}, ни шаблон Oh My Zsh")

        if rc.exists():
            self.backup(rc)

        # 1) путь к oh-my-zsh
        zsh_env_line = f'export ZSH="{home}/.oh-my-zsh"'
        if re.search(r"^export ZSH=", content, flags=re.M):
            content = re.sub(r"^export ZSH=.*$", zsh_env_line, content, flags=re.M)
        else:
            content = zsh_env_line + "\n\n" + content

        # 2) тема
        if re.search(r"^\s*ZSH_THEME=", content, flags=re.M):
            content = re.sub(r"^\s*ZSH_THEME=.*$", f'ZSH_THEME="{theme_name}"',
                             content, flags=re.M)
        else:
            content = content.replace(
                zsh_env_line, zsh_env_line + f'\n\nZSH_THEME="{theme_name}"', 1)

        # 3) плагины: объединяем с существующими, syntax-highlighting — последним
        wanted = list(PLUGIN_REPOS.keys())
        m = re.search(r"^\s*plugins=\(([^)]*)\)", content, flags=re.M)
        if m:
            have = m.group(1).split()
            merged = []
            for p in have + wanted:
                if p and p not in merged:
                    merged.append(p)
            merged = [p for p in merged if p != SYNTAX_PLUGIN] + [SYNTAX_PLUGIN]
            content = re.sub(r"^\s*plugins=\([^)]*\)",
                             "plugins=(" + " ".join(merged) + ")",
                             content, flags=re.M)
        else:
            plugin_line = f"plugins=({SYNTAX_PLUGIN})"
            content = content.replace(
                f'ZSH_THEME="{theme_name}"',
                f'ZSH_THEME="{theme_name}"\n\n{plugin_line}', 1)
        ok(f"плагины ({who}): {' '.join(wanted)}, {SYNTAX_PLUGIN} — последним")

        self._write_rc(home, content, as_sudo)
        ok(f"тема {theme_name} включена для {who} -> {rc}")

    def install_plugin(self, name, home: Path, as_sudo=False):
        dest = home / ".oh-my-zsh" / "custom" / "plugins" / name
        if dest.joinpath(".git").exists() or dest.joinpath(f"{name}.plugin.zsh").exists():
            ok(f"плагин {name} уже установлен ({'root' if as_sudo else 'пользователь'})")
            return
        self.run(["git", "clone", "--depth=1", PLUGIN_REPOS[name], str(dest)],
                 desc=f"плагин {name} -> {dest}", as_sudo=as_sudo, check=True)

    # ---- смена оболочки ----

    def change_shell(self, user, as_sudo=False):
        zsh_path = self.which("zsh") or "/usr/bin/zsh"
        cur = self.current_shell(user, as_sudo=as_sudo)
        if cur == zsh_path:
            ok(f"оболочка {user} уже zsh")
            return
        self.run(["chsh", "-s", zsh_path, user],
                 desc=f"chsh -s {zsh_path} {user}", as_sudo=as_sudo, check=True)
        ok(f"оболочка для {user} изменена на zsh")

    # ---- темы по ссылке ----

    def resolve_theme_url(self, url):
        """Вернуть имя темы для ZSH_THEME. Скачивает файл или клонирует репозиторий."""
        tmp_base = self.workdir / "themes"
        tmp_base.mkdir(parents=True, exist_ok=True)
        if re.search(r"\.zsh-theme$", url.split("?")[0]):
            dest = tmp_base / Path(urlparse(url).path).name
            self.run(["curl", "-fsSL", "-o", str(dest), url],
                     desc=f"скачивание темы {url}", check=True)
            custom = self.home / ".oh-my-zsh" / "custom" / "themes"
            custom.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, custom / dest.name)
            return dest.stem
        # иначе считаем git-репозиторием
        dest = tmp_base / Path(urlparse(url).path.rstrip("/")).name.replace(".git", "")
        if not dest.exists():
            self.run(["git", "clone", "--depth=1", url, str(dest)],
                     desc=f"клон темы {url}", check=True)
        for candidate in dest.rglob("*.zsh-theme"):
            custom = self.home / ".oh-my-zsh" / "custom" / "themes"
            custom.mkdir(parents=True, exist_ok=True)
            shutil.copy2(candidate, custom / candidate.name)
            return candidate.stem
        die(f"в {url} не найдено ни одного файла *.zsh-theme")

    # ---- gnome-terminal ----

    def _term_profile(self):
        out = self.run(["gsettings", "get", "org.gnome.Terminal.ProfilesList", "default"],
                       quiet=True)
        if not out:
            return None, None
        uuid = out.strip().strip("'\"")
        return (f"org.gnome.Terminal.Legacy.Profile:"
                f"/org/gnome/terminal/legacy/profiles:/:{uuid}/"), \
               f"/org/gnome/terminal/legacy/profiles:/:{uuid}/"

    def apply_terminal(self, restore=False):
        step("[6/6] Профиль gnome-terminal (Darkblood)")
        gkey, dpath = self._term_profile()
        if not gkey:
            warn("профиль gnome-terminal не найден — пропускаю шаг")
            return
        # бэкап текущего профиля
        dump = self.run(["dconf", "dump", dpath], quiet=True)
        if dump and not self.dry:
            stamp = time.strftime("%Y%m%d-%H%M%S")
            bak = self.backup_dir / f"gnome-terminal-profile.bak-{stamp}"
            bak.write_text(dump, encoding="utf-8")
            self.prune_backups("gnome-terminal-profile")
            ok(f"бэкап профиля: {bak}")

        if restore:
            latest = sorted(self.backup_dir.glob("gnome-terminal-profile.bak-*"))
            if not latest:
                warn("бэкап профиля не найден — нечего возвращать")
                return
            self.run(["dconf", "load", dpath],
                     input_text=latest[-1].read_text(encoding="utf-8"),
                     desc=f"возврат профиля из {latest[-1].name}", check=True)
            ok("прежний профиль gnome-terminal восстановлен")
            return

        settings = {
            "use-theme-colors": "false",
            "background-color": "'#000000'",
            "foreground-color": "'#e6e6e6'",
            "palette": "[" + ", ".join(f"'{c}'" for c in DARKBLOOD_PALETTE) + "]",
        }
        for key, value in settings.items():
            if self.dry:
                info(f"[dry-run] {key} = {value}")
                continue
            proc = subprocess.run(["gsettings", "set", gkey, key, value],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if proc.returncode != 0:
                warn(f"не удалось задать {key} (см. версию gnome-terminal)")
        if not self.dry:
            ok("фон #000000, светлый текст, палитра Darkblood применены")

    # ---- проверка состояния ----

    def check(self):
        step("Проверка состояния")
        root_home = Path("/root")
        omz_user = self.home / ".oh-my-zsh" / "ohmyzsh.sh"
        omz_root = self.sudo_read_file(root_home / ".oh-my-zsh" / "ohmyzsh.sh")
        rows = [
            ("zsh", "установлен" if self.which("zsh") else "НЕТ"),
            ("git", "установлен" if self.which("git") else "НЕТ"),
            ("oh-my-zsh (пользователь)", "есть" if omz_user.exists() else "НЕТ"),
            ("oh-my-zsh (root)", "есть" if omz_root else "НЕТ"),
        ]
        for user, sudo, home in ((self.user, False, self.home),
                                 ("root", True, root_home)):
            rc = self.sudo_read_file(home / ".zshrc") if sudo else \
                 ((home / ".zshrc").read_text() if (home / ".zshrc").exists() else "")
            m = re.search(r'ZSH_THEME="?([^"\s]+)', rc or "")
            shell = self.current_shell(user, as_sudo=sudo)
            rows.append((f"тема zsh ({user})", m.group(1) if m else "не задана"))
            rows.append((f"оболочка ({user})", shell or "?"))
        for label, val in rows:
            print(f"  {label:<28} {val}")

    # ---- основной сценарий ----

    def main(self, args):
        if os.geteuid() == 0:
            die("запускайте под обычным пользователем — sudo для root-части "
                "скрипт вызовет сам")
        if not self.which("sudo"):
            die("sudo не найден: без него не обновить /root и /etc/shells")

        if args.check:
            self.check()
            return
        if args.restore_terminal:
            self.apply_terminal(restore=True)
            return

        theme = args.theme
        if args.theme_url:
            info("работаю с темой по ссылке")
            theme = self.resolve_theme_url(args.theme_url)
            ok(f"тема по ссылке готова: {theme}")

        self.ensure_packages()

        step("[2/6] Oh My Zsh (пользователь и root)")
        self.install_omz(self.home, as_sudo=False)
        self.install_omz(Path("/root"), as_sudo=True)

        step("[3/6] Плагины: автодополнение + подсветка синтаксиса (у обоих)")
        if not args.no_plugins:
            for name in PLUGIN_REPOS:
                self.install_plugin(name, self.home, as_sudo=False)
                self.install_plugin(name, Path("/root"), as_sudo=True)

        step("[4/6] Тема и конфигурация zsh (пользователь и root)")
        self.configure_zshrc(self.home, theme, as_sudo=False)
        self.configure_zshrc(Path("/root"), theme, as_sudo=True)

        if args.chsh:
            step("[5/6] Оболочка по умолчанию (пользователь и root)")
            self.change_shell(self.user, as_sudo=False)
            self.change_shell("root", as_sudo=True)
        else:
            info("[5/6] смена оболочки пропущена (--no-chsh)")

        if not args.no_terminal:
            self.apply_terminal(restore=False)
        else:
            info("[6/6] gnome-terminal не трогаем (--no-terminal)")

        step("Готово")
        print(f"""
{GREEN}Установка завершена.{RESET}
Чтобы изменения вступили в силу:
  • у себя:   {BOLD}exec zsh{RESET}  (или просто откройте новый терминал)
  • под root: {BOLD}sudo -i{RESET} — увидите то же приглашение darkblood
Приглашение: {DIM}┌[user@host] [путь] [master ⚡] └[~]>{RESET}
Команды будут подсвечиваться на лету: зелёный — валидная, красный — ошибка.
Откат терминала: python3 {Path(__file__).name} --restore-terminal
""")


# ---------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(
        description="zsh + Oh My Zsh + darkblood для пользователя и root, "
                    "подсветка синтаксиса и тёмный gnome-terminal")
    p.add_argument("--theme", default=DEFAULT_THEME,
                   help=f"тема Oh My Zsh (по умолчанию {DEFAULT_THEME})")
    p.add_argument("--theme-url", metavar="URL",
                   help="ссылка на .zsh-theme или git-репозиторий с темой")
    p.add_argument("--dry-run", action="store_true", help="показать план без изменений")
    p.add_argument("--check", action="store_true", help="только показать текущее состояние")
    p.add_argument("--restore-terminal", action="store_true",
                   help="вернуть прежний профиль gnome-terminal из бэкапа")
    p.add_argument("--no-terminal", action="store_true", help="не менять gnome-terminal")
    p.add_argument("--no-plugins", action="store_true", help="не устанавливать плагины")
    p.add_argument("--no-chsh", dest="chsh", action="store_false", default=True,
                   help="не менять оболочку по умолчанию")
    args = p.parse_args()
    Setup(dry=args.dry_run).main(args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        sys.exit(130)
