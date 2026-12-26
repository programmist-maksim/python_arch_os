#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_apply_ui.py — применяет настройки терминала st и цветовой схемы vim.
Запускать БЕЗ sudo, из обычной сессии пользователя:
    python3 fix_apply_ui.py
Скрипт:
  1) применяет ~/.Xresources (xrdb -merge) и проверяет базу (xrdb -query);
  2) убирает флаги шрифта (-f / -F) у запуска st в конфиге i3,
     чтобы X-ресурсы не перебивались;
  3) убеждается, что colorscheme electric_yellow лежит там, где его видит vim;
  4) делает colorscheme ПОСЛЕДНЕЙ строкой .vimrc (перекрытия уходят);
  5) печатает сводку и подсказку, как перезапустить окна.
"""

import datetime
import os
import re
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~")
XRES = os.path.join(HOME, ".Xresources")
VIMRC = os.path.join(HOME, ".vimrc")
I3_CONFIG = os.path.join(HOME, ".config", "i3", "config")
SCHEME = "electric_yellow.vim"
SCHEME_CANDIDATES = [
    os.path.join(HOME, ".vim", "colors", SCHEME),
    os.path.join(HOME, ".config", "nvim", "colors", SCHEME),
    os.path.join(HOME, "python_arch_os", SCHEME),
]
SCHEME_DEST = os.path.join(HOME, ".vim", "colors", SCHEME)

changed = []


def backup(path):
    if os.path.exists(path):
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        dst = path + ".bak." + stamp
        shutil.copy2(path, dst)
        print(f"  резервная копия: {os.path.basename(dst)}")
        return dst
    return None


def write_backup(path, new_text):
    """Бэкап + запись, только если содержимое реально меняется."""
    try:
        old = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        old = None
    if old == new_text:
        return False
    backup(path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(new_text)
    changed.append(os.path.basename(path))
    return True


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True,
                              timeout=20, stdin=subprocess.DEVNULL)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None


def step_xrdb():
    print("[1/4] X-ресурсы (терминал st)")
    if not os.path.exists(XRES):
        print(f"  [!] {XRES} не найден — шаг пропущен")
        return
    r = run(["xrdb", "-merge", XRES])
    if r is None:
        print("  [!] xrdb недоступен или не запустился")
        return
    if r.returncode != 0:
        print(f"  [!] xrdb -merge: {r.stderr.strip()}")
        return
    print("  [v] ресурсы применены (xrdb -merge)")
    q = run(["xrdb", "-query"])
    if q and q.returncode == 0:
        hits = [l for l in q.stdout.splitlines() if ".st." in l or l.startswith("st.")]
        if hits:
            print("  [v] проверка (xrdb -query), ресурсы st в базе:")
            for l in hits[:5]:
                print("      " + l)
        else:
            print("  [!] в базе нет ресурсов st — проверьте имена ключей в .Xresources")


def step_i3_font_flag():
    print("[2/4] Конфиг i3: убираем флаг шрифта у st")
    if not os.path.exists(I3_CONFIG):
        print(f"  [!] {I3_CONFIG} не найден — шаг пропущен")
        return
    text = open(I3_CONFIG, encoding="utf-8", errors="replace").read()
    new_lines = []
    n = 0
    for line in text.splitlines():
        # строка запуска st с флагом шрифта -f/-F: обрезаем с него и до конца строки
        if (re.search(r"\b(?:exec|exec_always)\b", line)
                and re.search(r"\bst\b", line)
                and re.search(r"\s+-[fF]\s", line)):
            cut = re.search(r"\s+-[fF]\s", line)
            new_lines.append(line[:cut.start()].rstrip())
            n += 1
        else:
            new_lines.append(line)
    new_text = "\n".join(new_lines)
    if text.endswith("\n"):
        new_text += "\n"
    if n:
        write_backup(I3_CONFIG, new_text)
        print(f"  [v] удалено флагов шрифта: {n} — X-ресурсы теперь главный источник")
    else:
        print("  [v] флагов -f/-F у st в конфиге i3 нет — править нечего")


def step_scheme_file():
    print("[3/4] Файл цветовой схемы vim")
    src = next((p for p in SCHEME_CANDIDATES if os.path.exists(p)), None)
    if src is None:
        print("  [!] electric_yellow.vim не найден ни в ~/.vim/colors,")
        print("      ни в ~/.config/nvim/colors, ни в ~/python_arch_os")
        print("      vim ответит E185 — пришлите файл схемы, положу как надо")
        return
    os.makedirs(os.path.dirname(SCHEME_DEST), exist_ok=True)
    if not os.path.exists(SCHEME_DEST):
        shutil.copy2(src, SCHEME_DEST)
        changed.append("colors/electric_yellow.vim")
        print(f"  [v] схема скопирована: {src} -> {SCHEME_DEST}")
    else:
        print("  [v] схема уже на месте: " + SCHEME_DEST)


def step_vimrc():
    print("[4/4] .vimrc: colorscheme последней строкой")
    if not os.path.exists(VIMRC):
        print(f"  [!] {VIMRC} не найден — шаг пропущен")
        return
    lines = open(VIMRC, encoding="utf-8", errors="replace").read().splitlines()
    cs_idx = [i for i, l in enumerate(lines)
              if re.match(r"\s*(colorscheme|colo)\s+" + r"electric_yellow\s*$", l)]
    if not cs_idx:
        # строки с colorscheme вообще нет — добавляем
        lines.append("colorscheme electric_yellow")
        if write_backup(VIMRC, "\n".join(lines) + "\n"):
            print("  [v] colorscheme electric_yellow добавлен в конец .vimrc")
        return
    if cs_idx[-1] != len(lines) - 1:
        # удаляем все подключения схемы и ставим одно в самый конец
        keep = [l for i, l in enumerate(lines) if i not in cs_idx]
        keep.append("colorscheme electric_yellow")
        if write_backup(VIMRC, "\n".join(keep) + "\n"):
            print(f"  [v] перекрытий было: {len(cs_idx)} — схема перенесена в конец .vimrc")
    else:
        print("  [v] colorscheme уже последняя строка — править нечего")


def step_hint():
    print()
    print("Готово. Изменённые файлы: " + (", ".join(changed) if changed else "нет"))
    print("Важно: уже открытые окна ресурсы НЕ перечитывают. Перезапустите их:")
    print("  * терминалы st: закройте все ($mod+Shift+Q) и откройте новый ($mod+Return)")
    print("    либо выполните:  pkill st   — и откройте новый терминал")
    print("  * vim: откройте файл заново; в текущей сессии — :colorscheme electric_yellow")


def main():
    if os.geteuid() == 0:
        print("[!] Запуск от root. Ресурсы применятся к чужой сессии.")
        print("    Перезапустите без sudo: python3 fix_apply_ui.py")
        sys.exit(1)
    if run(["xrdb", "-query"]) is None:
        print("[!] xrdb недоступен — вы в X-сессии? Проверьте: echo $DISPLAY")
        print("    Правки конфигов всё равно будут выполнены, а ресурсы —")
        print("    применятся при следующем запуске из X-сессии.")
    step_xrdb()
    step_i3_font_flag()
    step_scheme_file()
    step_vimrc()
    step_hint()


if __name__ == "__main__":
    main()
