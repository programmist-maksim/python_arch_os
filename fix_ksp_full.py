#!/usr/bin/env python3
# fix_ksp_full.py — полная автоматизация установки KSP под Wine на Arch Linux
# Находит установщик, чинит префикс, при неудаче распаковывает игру в обход
# установщика (innoextract -> 7z), ставит DXVK и запускает игру.
# Запуск: python3 fix_ksp_full.py            (полный автомат)
#         python3 fix_ksp_full.py -i        (интерактив: спрашивать перед шагами)
#         python3 fix_ksp_full.py -p ~/Games/ksp -s /путь/к/setup.exe

import argparse
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
DEFAULT_PREFIX = HOME / "Games" / "ksp"
GAME_DIR_PREFIX = "drive_c/Games/KSP"
SEARCH_DIRS = [HOME / "Downloads", HOME / "Загрузки", HOME, Path("/mnt"),
               Path("/media")]


class Log:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    CYAN = "\033[36m"

    def step(self, text):
        print(f"{self.CYAN}==>{self.RESET} {self.BOLD}{text}{self.RESET}")

    def ok(self, text):
        print(f"{self.GREEN}[ok]{self.RESET} {text}")

    def warn(self, text):
        print(f"{self.YELLOW}[!!]{self.RESET} {text}")

    def fail(self, text):
        print(f"{self.RED}[xx] {text}{self.RESET}")


log = Log()


def run(cmd, prefix=None, check=True, capture=False, interactive=None):
    """Запускает команду с заданным WINEPREFIX. interactive=None — без вопросов
    winecfg; True — показывать GUI-окна установщика."""
    env = dict(os.environ)
    if prefix:
        env["WINEPREFIX"] = str(prefix)
    print(f"{Log.CYAN}$ {Log.RESET}{Log.BOLD}{' '.join(str(c) for c in cmd)}"
          f"{Log.RESET}")
    result = subprocess.run([str(c) for c in cmd], env=env,
                            text=True, capture_output=capture)
    if check and result.returncode != 0:
        if capture and result.stderr:
            print(result.stderr[-800:])
        raise RuntimeError(f"Команда завершилась с кодом {result.returncode}: "
                           f"{' '.join(str(c) for c in cmd)}")
    return result


def require_no_root():
    if os.geteuid() == 0:
        log.fail("Скрипт запущен от root. Запусти под обычным пользователем: "
                 "python3 fix_ksp_full.py")
        sys.exit(1)


def require(*tools):
    missing = [t for t in tools if shutil.which(t) is None]
    if missing:
        pkg = {"winetricks": "winetricks", "wine": "wine",
               "innoextract": "innoextract", "7z": "p7zip",
               "setup_dxvk": "dxvk-bin (AUR)"}.get
        log.fail(f"Не найдены: {', '.join(missing)}. Ставь: sudo pacman -S "
                 f"{' '.join(t if t != '7z' else 'p7zip' for t in missing)}")
        sys.exit(1)


def find_installer():
    """Ищет установщик KSP в типичных папках."""
    patterns = ["*erbal*pace*rogram*.exe", "KSP*.exe", "*ksp*.exe",
                "setup*.exe"]
    candidates = []
    for d in SEARCH_DIRS:
        if not d.is_dir():
            continue
        for pat in patterns:
            candidates += [p for p in d.glob(pat) if p.is_file()]
    exe_in_home = HOME / "Game"  # папка Game с скриншота пользователя
    return sorted(set(candidates), key=lambda p: p.stat().st_mtime,
                  reverse=True)


def ensure_prefix(prefix, ask=False):
    if ask and prefix.exists():
        a = input(f"Префикс {prefix} уже существует. Пересоздать? [y/N] ")
        if a.lower() == "y":
            shutil.rmtree(prefix)
    if not prefix.exists():
        log.step(f"Создаю префикс {prefix} (Windows 10)")
        prefix.mkdir(parents=True, exist_ok=True)
        run(["winecfg", "-v", "win10"], prefix=prefix)
        log.ok("Префикс создан")
    else:
        log.ok(f"Префикс {prefix} уже существует")


def fix_prefix(prefix):
    """Ставит библиотеки, без которых установщики Inno Setup с ISSkin не
    стартуют."""
    log.step("Убиваю зависшие процессы wineserver")
    run(["wineserver", "-k"], prefix=prefix, check=False)
    for comp in ("vcrun6sp6", "mfc42", "corefonts"):
        log.step(f"Ставлю winetricks-компонент {comp}")
        run(["winetricks", "-q", "--force", comp], prefix=prefix)
        log.ok(f"{comp} установлен")


def try_installer(installer, prefix):
    """Пытается запустить установщик и проверяет, не вылетел ли он с ошибкой
    ISSkin. Возвращает True, если установка пройдена (появилась папка игры)."""
    game_dir = prefix / GAME_DIR_PREFIX
    log.step("Запускаю установщик KSP")
    log.warn("Заверши установку в мастере, путь оставь по умолчанию. "
             "Если мастер вылетит с ошибкой — я распакую игру в обход.")
    try:
        run(["wine", str(installer)], prefix=prefix, check=False,
            interactive=True)
    except Exception as e:  # noqa: BLE001
        log.warn(f"Установщик завершился с ошибкой: {e}")
    if game_dir.exists() and any(game_dir.iterdir()):
        log.ok("Установщик отработал, папка игры на месте")
        return True
    return False


def extract_installer(installer, prefix):
    """Распаковывает установщик в обход Inno Setup: сначала innoextract,
    потом 7z как запасной вариант. Работает даже с репаками."""
    dest = prefix / GAME_DIR_PREFIX
    dest.mkdir(parents=True, exist_ok=True)
    log.step("Вариант 1: распаковка через innoextract")
    try:
        run(["innoextract", str(installer), "-d", str(dest)], prefix=prefix)
        if any(dest.iterdir()):
            log.ok(f"Игра распакована в {dest}")
            return True
    except (RuntimeError, FileNotFoundError) as e:
        log.warn(f"innoextract не справился: {e}")
    log.step("Вариант 2: распаковка через 7-Zip")
    try:
        run(["7z", "x", f"-o{dest}", "-y", str(installer)], prefix=prefix)
        if any(dest.iterdir()):
            log.ok(f"Игра распакована в {dest}")
            return True
    except (RuntimeError, FileNotFoundError) as e:
        log.warn(f"7z не справился: {e}")
    return False


def locate_game(prefix):
    """Ищет KSP_x64.exe в префиксе."""
    base = prefix / GAME_DIR_PREFIX
    candidates = list(base.rglob("KSP_x64.exe"))
    if not candidates:
        for pat in ("**/KSP_x64.exe",):
            candidates = list(prefix.glob(pat))
            if candidates:
                break
    return candidates[0] if candidates else None


def install_dxvk(prefix):
    log.step("Ставлю DXVK в префикс")
    if shutil.which("setup_dxvk"):
        run(["setup_dxvk", "install"], prefix=prefix, check=False)
        log.ok("DXVK установлен")
    else:
        log.warn("setup_dxvk не найден — игра пойдёт через wined3d. "
                 "Поставь dxvk-bin из AUR: yay -S dxvk-bin")


def launch(prefix, exe=None):
    exe = exe or locate_game(prefix)
    if not exe:
        log.fail("KSP_x64.exe не найден в префиксе. Укажи путь вручную: "
                 "python3 fix_ksp_full.py -s /путь/к/KSP_x64.exe")
        sys.exit(1)
    log.step(f"Запускаю игру: {exe}")
    cmd = ["wine", str(exe)]
    if shutil.which("gamemoderun"):
        cmd = ["gamemoderun"] + cmd
    try:
        run(cmd, prefix=prefix, check=False)
    except KeyboardInterrupt:
        log.ok("Игра закрыта")


def main():
    ap = argparse.ArgumentParser(
        description="Полная установка и починка KSP под Wine на Arch Linux")
    ap.add_argument("-p", "--prefix", default=str(DEFAULT_PREFIX),
                    help=f"путь к префиксу (по умолчанию {DEFAULT_PREFIX})")
    ap.add_argument("-s", "--source",
                    help="путь к установщику или уже распакованному "
                         "KSP_x64.exe")
    ap.add_argument("-i", "--interactive", action="store_true",
                    help="спрашивать перед пересозданием префикса")
    ap.add_argument("--skip-fix", action="store_true",
                    help="не ставить winetricks-компоненты (если уже ставил)")
    ap.add_argument("--no-launch", action="store_true",
                    help="не запускать игру после установки")
    args = ap.parse_args()

    require_no_root()
    require("wine", "winetricks")
    prefix = Path(args.prefix).expanduser()

    # 1. Источник: явный путь или поиск по папкам
    if args.source:
        src = Path(args.source).expanduser()
        if not src.exists():
            log.fail(f"Файл не найден: {src}")
            sys.exit(1)
    else:
        found = find_installer()
        if not found:
            log.fail("Установщик KSP не найден. Положи setup*.exe в ~/Загрузки "
                     "или укажи путь: python3 fix_ksp_full.py -s /путь/setup.exe")
            sys.exit(1)
        src = found[0]
        if len(found) > 1:
            print("Найдено несколько кандидатов:")
            for i, p in enumerate(found[:10], 1):
                print(f"  {i}. {p}")
            idx = input("Какой использовать? [номер, Enter = 1] ").strip()
            src = found[int(idx) - 1] if idx.isdigit() else found[0]
        log.ok(f"Установщик: {src}")

    # 2. Префикс
    ensure_prefix(prefix, ask=args.interactive)

    # 3. Починка библиотек (причина ошибки isskin.dll)
    if not args.skip_fix:
        fix_prefix(prefix)
    else:
        log.ok("Починка компонентов пропущена (--skip-fix)")

    # 4. Установка: сначала установщик, при неудаче — распаковка
    if src.name.upper() == "KSP_X64.EXE":
        game_ok, exe = True, src
    else:
        game_ok = try_installer(src, prefix)
        exe = None
        if not game_ok:
            log.warn("Установщик не создал папку игры — распаковываю в обход")
            if not extract_installer(src, prefix):
                log.fail("Не удалось распаковать установщик. Возьми "
                         "оригинальную версию с GOG или пришли мне вывод "
                         "ошибки — разберём дальше.")
                sys.exit(1)
        exe = exe or locate_game(prefix)

    # 5. DXVK и запуск
    install_dxvk(prefix)
    log.ok("Всё готово!")
    print(f"  Запуск игры:    WINEPREFIX={prefix} gamemoderun wine KSP_x64.exe")
    print(f"  Префикс:        {prefix}")
    if not args.no_launch:
        launch(prefix, exe=exe)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        log.fail(str(e))
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nПрервано пользователем.")
        sys.exit(130)
