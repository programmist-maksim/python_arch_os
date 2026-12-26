#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_all_ui.py — универсальный исправитель терминала st и vim для окружения Electric Yellow.

Сам определяет реальную ситуацию и чинит по факту, а не вслепую:

1. Проверяет, какой st установлен и умеет ли он читать X-ресурсы:
   - если умеет — применяет xrdb -merge и следит, чтобы в конфиге i3 НЕ было
     флага -f (он перебивает ресурсы);
   - если НЕ умеет (сборка без поддержки xrdb) — наоборот, прописывает шрифт
     флагом -f в строку запуска st в конфиге i3.
2. Проверяет, что строка запуска терминала в конфиге i3 вообще вызывает st.
3. Определяет, что на самом деле лежит за командой vim: настоящий vim
   или neovim. Для neovim схему кладёт в ~/.config/nvim/colors и подключает
   в ~/.config/nvim/init.vim, для vim — в ~/.vim/colors и .vimrc.
4. Применяет X-ресурсы и печатает понятный итог с шагами перезапуска.

Запускать БЕЗ sudo, обычным пользователем.
"""

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
I3_CONFIG = HOME / ".config" / "i3" / "config"
XRES = HOME / ".Xresources"
VIM_SCHEME = "electric_yellow"
PIXELSIZE = "15"

FONT_SPEC = "monospace:pixelsize=" + PIXELSIZE

changed = []
notes = []


def stamp():
    return time.strftime("%Y%m%d-%H%M%S")


def backup(path: Path):
    if path.exists():
        bak = path.with_name(path.name + ".bak." + stamp())
        shutil.copy2(path, bak)
        print(f"  резервная копия: {bak.name}")


def edit_file(path: Path, transform) -> bool:
    """Применяет transform к тексту файла. Возвращает True, если файл изменён."""
    if not path.exists():
        notes.append(f"файл не найден: {path}")
        return False
    original = path.read_text(encoding="utf-8", errors="replace")
    new = transform(original)
    if new == original:
        return False
    backup(path)
    path.write_text(new, encoding="utf-8")
    changed.append(str(path))
    return True


def run(cmd, timeout=10):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout, stdin=subprocess.DEVNULL)
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as e:
        class R:  # заглушка с тем же интерфейсом
            returncode = -1
            stdout = ""
            stderr = str(e)
        return R()


def section(title):
    print(f"\n[{title}]")


def ok(msg):
    print(f"  [v] {msg}")


def warn(msg):
    print(f"  [!] {msg}")


# ---------------------------------------------------------------- st

def st_binary():
    p = run(["which", "st"])
    path = p.stdout.strip()
    return path if p.returncode == 0 and path else None


def st_supports_xresources(bin_path) -> bool:
    """Ищет в бинарнике st строку 'st.font' — маркер патча XRESOURCES."""
    try:
        data = Path(bin_path).read_bytes()
    except OSError:
        return False
    return b"st.font" in data or b"st.barfont" in data


def fix_st():
    section("1/4 Терминал st: определяем, как он принимает настройки")
    bin_path = st_binary()
    if not bin_path:
        warn("st не найден в PATH. Установите: sudo pacman -S st")
        notes.append("st не установлен")
        return None

    supports = st_supports_xresources(bin_path)
    if supports:
        ok(f"st найден: {bin_path}; X-ресурсы поддерживаются")
    else:
        ok(f"st найден: {bin_path}; X-ресурсы НЕ поддерживаются этой сборкой")
        print("      -> шрифт зададим флагом -f прямо в конфиге i3")

    if supports:
        # Применяем ресурсы и следим, чтобы флага -f не было.
        if XRES.exists():
            r = run(["xrdb", "-merge", str(XRES)])
            if r.returncode == 0:
                q = run(["xrdb", "-query"])
                n_st = len([l for l in q.stdout.splitlines()
                            if l.strip().startswith("st.")])
                if n_st:
                    ok(f"X-ресурсы применены, в базе {n_st} записей st.*")
                else:
                    warn("xrdb -merge прошёл, но записей st.* в базе нет — "
                         "проверьте имена ключей в ~/.Xresources")
            else:
                warn(f"xrdb -merge не удался: {r.stderr.strip()}")
        else:
            warn("~/.Xresources не найден")

        def strip_font_flag(text):
            # убираем -f/-F "...spec..." в строках exec st
            return re.sub(
                r'(exec[^\n]*\bst\s+(?:--no-startup-id\s+)?)\s*-f\s+(?:"[^"]*"|\'[^\']*\'|\S+)',
                r"\1", text, flags=re.IGNORECASE)
        removed = edit_file(I3_CONFIG, strip_font_flag)
        if removed:
            ok("убрали флаг -f у st в конфиге i3 (он перебивал X-ресурсы)")
        else:
            ok("флагов -f/-F у st в конфиге i3 нет — всё чисто")
        return supports

    # Сборка без xrdb: прописываем шрифт флагом.
    def add_font_flag(text):
        # ловим и "exec st", и "bindsym ... exec st"
        pat = re.compile(r"^(.*exec\s+(?:--no-startup-id\s+)?st)(\s+[^#\n]*)?$",
                         re.MULTILINE)
        def repl(m):
            base, rest = m.group(1), m.group(2) or ""
            if "-f " in rest or "-F " in rest:
                return m.group(0)
            return f'{base} -f "{FONT_SPEC}"{rest}'
        new = pat.sub(repl, text)
        return new
    added = edit_file(I3_CONFIG, add_font_flag)
    if added:
        ok(f'флаг шрифта прописан в конфиге i3: st -f "{FONT_SPEC}"')
    else:
        warn("не нашёл строку запуска st в конфиге i3 — "
             "смотрите раздел «Строка запуска» ниже")
    return supports


def show_launch_lines():
    section("Строка запуска терминала в конфиге i3")
    if not I3_CONFIG.exists():
        warn("конфиг i3 не найден")
        return
    for line in I3_CONFIG.read_text(encoding="utf-8", errors="replace").splitlines():
        if re.search(r"\bst\b", line) and ("exec" in line or "bindsym" in line):
            print(f"      {line.strip()}")
            if "exec" in line and "st" in line and not re.search(r"\bst\b", line.split("exec", 1)[1]):
                warn("строка вызывает что-то другое, а не st — терминал настроен иначе")


# ---------------------------------------------------------------- vim

def fix_vim():
    section("2/4 Vim: определяем, vim это или neovim")
    real = None
    p = run(["sh", "-c", "readlink -f $(which vim) 2>/dev/null"])
    if p.returncode == 0 and p.stdout.strip():
        real = p.stdout.strip()
    is_nvim = bool(real and "nvim" in os.path.basename(real).lower())

    if is_nvim:
        ok(f"vim ссылается на neovim ({real}) — работаем с ~/.config/nvim")
        cfg_dir = HOME / ".config" / "nvim"
        init_file = cfg_dir / "init.vim"
        colors_dir = cfg_dir / "colors"
    else:
        ok(f"настоящий vim: {real or '~/.vim'}")
        cfg_dir = HOME / ".vim"
        init_file = HOME / ".vimrc"
        colors_dir = cfg_dir / "colors"

    # ищем схему там, где её могли положить ранее
    candidates = [
        HOME / ".vim" / "colors" / f"{VIM_SCHEME}.vim",
        HOME / ".config" / "nvim" / "colors" / f"{VIM_SCHEME}.vim",
        HOME / "python_arch_os" / f"{VIM_SCHEME}.vim",
    ]
    src = next((c for c in candidates if c.exists()), None)
    if src is None:
        warn(f"файл схемы {VIM_SCHEME}.vim не найден ни в ~/.vim/colors, "
             "ни в ~/.config/nvim/colors, ни в ~/python_arch_os")
        notes.append("схема не найдена")
    else:
        colors_dir.mkdir(parents=True, exist_ok=True)
        dst = colors_dir / f"{VIM_SCHEME}.vim"
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
            changed.append(str(dst))
            ok(f"схема скопирована: {dst}")
        else:
            ok(f"схема уже на месте: {dst}")

    line = f"colorscheme {VIM_SCHEME}"
    def ensure_last(text):
        # убираем прежние подключения и ставим последней строкой
        body = [l for l in text.splitlines() if l.strip() != line]
        while body and body[-1].strip() == "":
            body.pop()
        return "\n".join(body + ["", line, ""]) if body else line + "\n"

    init_file.parent.mkdir(parents=True, exist_ok=True)
    if init_file.exists():
        was = edit_file(init_file, ensure_last)
        if was:
            ok(f"{init_file}: colorscheme подключён последней строкой")
        else:
            ok(f"{init_file}: colorscheme уже последняя строка")
    else:
        init_file.write_text(line + "\n", encoding="utf-8")
        changed.append(str(init_file))
        ok(f"создан {init_file} с colorscheme")

    # тихий автотест: принимает ли редактор схему
    vim_cmd = "nvim" if is_nvim else "vim"
    t = run([vim_cmd, "-u", str(init_file), "+colorscheme " + VIM_SCHEME, "+qa"],
            timeout=15)
    if t.returncode == 0:
        ok(f"{vim_cmd} принял схему без ошибок (автотест пройден)")
    else:
        err = (t.stderr or t.stdout or "").strip().splitlines()
        tail = err[-1] if err else "нет вывода"
        warn(f"{vim_cmd} ответил на схему: {tail}")
        notes.append(f"автотест {vim_cmd}: {tail}")


# ---------------------------------------------------------------- picture

def fix_wallpaper_and_reload():
    section("3/4 Фон и перезагрузка i3")
    display = os.environ.get("DISPLAY", "")
    if not display:
        warn("DISPLAY не задан — запускайте из сессии i3, иначе feh/xrdb не сработают")
        notes.append("нет DISPLAY")
    if shutil.which("feh"):
        r = run(["feh", "--bg-color", "#000000"])
        if r.returncode == 0:
            ok("чёрный фон применён (feh)")
        else:
            warn("feh не смог установить фон")
    elif shutil.which("xsetroot"):
        r = run(["xsetroot", "-solid", "#000000"])
        if r.returncode == 0:
            ok("чёрный фон применён (xsetroot)")
        else:
            warn("xsetroot не смог установить фон")
    else:
        warn("нет ни feh, ни xsetroot: sudo pacman -S feh")

    if display:
        r = run(["i3-msg", "reload"])
        if r.returncode == 0:
            ok("i3 перезагружен (i3-msg reload)")
        else:
            warn("i3-msg reload не ответил")


# ---------------------------------------------------------------- итог

def summary():
    section("4/4 Итог")
    if changed:
        print("  изменённые файлы:")
        for c in changed:
            print(f"    - {c}")
    else:
        print("  изменённых файлов нет — всё уже было в порядке")
    if notes:
        print("  требует внимания:")
        for n in notes:
            print(f"    - {n}")
    print("""
Важно: уже открытые окна ресурсы НЕ перечитывают. Перезапустите их:
  * терминалы st: pkill st — и откройте новый ($mod+Return)
  * vim: откройте файл заново; в текущей сессии — :colorscheme electric_yellow
""")


def main():
    if os.geteuid() == 0:
        print("Скрипт запущен от root. Перезапустите без sudo:")
        print("  python3 fix_all_ui.py")
        sys.exit(1)
    print("Electric Yellow: универсальное исправление терминала и vim")
    supports = fix_st()
    show_launch_lines()
    fix_vim()
    fix_wallpaper_and_reload()
    summary()


if __name__ == "__main__":
    main()
