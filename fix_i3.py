#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# fix_i3.py — патч для i3_python.py (v3)
#
# Что исправляет:
#   1) run(["xrdb"]) -> run(["xrdb", "-query"]): xrdb без аргументов ждёт
#      данные из stdin и вечно висит, из-за чего падает TimeoutExpired;
#   2) в subprocess.run внутри run() добавляет stdin=subprocess.DEVNULL,
#      чтобы ни одна команда не ждала ввод;
#   3) убирает устаревший флаг --experimental-backends у picom
#      (в picom 10+ его нет, из-за него демон падает при старте);
#   4) добавляет в main() проверку запуска под sudo: настройка i3 и picom
#      работает от пользователя, от root picom не увидит ваш DISPLAY.
#
# Запуск:  python3 fix_i3.py [путь к i3_python.py]
# Идемпотентен: повторный запуск ничего не ломает.
# Перед правками создаёт резервную копию *.bak.<дата-время>.

import ast
import os
import re
import shutil
import sys
from datetime import datetime


def msg(s):
    print(s, flush=True)


def main():
    import os as _os
    if _os.geteuid() == 0:
        msg("[!] Скрипт запущен от root. Запустите без sudo:")
        msg("    python3 fix_i3.py")
        msg("    Настройки i3/picom работают от пользователя.")
        return 1

    target = sys.argv[1] if len(sys.argv) > 1 else "i3_python.py"
    if not os.path.isfile(target):
        msg("[!] Файл не найден: " + target)
        msg("    Запустите из папки со скриптом или укажите путь:")
        msg("    python3 fix_i3.py /путь/к/i3_python.py")
        return 1

    with open(target, "r", encoding="utf-8") as f:
        src = f.read()

    backup = target + ".bak." + datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(target, backup)
    msg("[i] Резервная копия: " + backup)

    text = src
    changes = []

    # --- 1. xrdb без аргументов -> xrdb -query -----------------------------
    pat_xrdb = re.compile(r'run\(\[\s*"xrdb"\s*\]\)')
    if pat_xrdb.search(text):
        text = pat_xrdb.sub('run(["xrdb", "-query"])', text)
        changes.append('run(["xrdb"]) -> run(["xrdb", "-query"])')
    elif 'run(["xrdb", "-query"])' in text:
        msg("[i] xrdb уже исправлен — пропускаю")

    # --- 2. stdin=DEVNULL в subprocess.run ---------------------------------
    pat_run = re.compile(
        r"(subprocess\.run\((?:[^()]|\([^()]*\))*?timeout\s*=\s*\d+)"
        r"((?:\s*,\s*stdin\s*=\s*[A-Za-z_.]+)?)\)"
    )

    def _fix_run(m):
        if m.group(2).strip():
            return m.group(0)  # stdin уже задан
        return m.group(1) + ", stdin=subprocess.DEVNULL)"

    new_text, n = pat_run.subn(_fix_run, text)
    if new_text != text:
        text = new_text
        changes.append("в subprocess.run добавлен stdin=subprocess.DEVNULL")
    elif "stdin=subprocess.DEVNULL" in text:
        msg("[i] stdin=DEVNULL уже добавлен — пропускаю")

    # --- 3. убрать --experimental-backends у picom -------------------------
    flag = "--experimental-backends"
    dq = '"'
    sq = "'"
    rx_list = [
        re.compile(re.escape(dq + flag + dq + ",") + r"\s*"),   # "флаг",
        re.compile(re.escape(sq + flag + sq + ",") + r"\s*"),   # 'флаг',
        re.compile(re.escape("," + dq + flag + dq)),            # ,"флаг"
        re.compile(re.escape("," + sq + flag + sq)),            # ,'флаг'
        re.compile(r"(?<=\s)" + re.escape(flag) + r"\b\s*"),    # голый флаг
    ]
    fixed_flag = False
    for rx in rx_list:
        new_text, n = rx.subn("", text)
        if n:
            text = new_text
            fixed_flag = True
    if fixed_flag:
        changes.append("убран устаревший флаг picom --experimental-backends")

    # --- 4. предупреждение о sudo в main() ---------------------------------
    sudo_check = (
        "    import os as _os\n"
        "    if _os.geteuid() == 0:\n"
        '        print("[!] Скрипт запущен от root. Запустите без sudo: "\n'
        '              "python3 " + __file__)\n'
        '        print("    От root picom не увидит ваш DISPLAY.")\n'
        "        sys.exit(1)\n"
        "\n"
    )
    pat_main = re.compile(r"(def main\(\)\s*:\n)")
    if "geteuid" not in text and pat_main.search(text):
        text = pat_main.sub(lambda m: m.group(1) + sudo_check, text, count=1)
        changes.append("в main() добавлена проверка на запуск под sudo")

    if not changes:
        msg("[OK] Править нечего: исправления уже применены или паттерны не найдены.")
        msg("     Если ошибка осталась — пришлите сам i3_python.py.")
        return 0

    try:
        ast.parse(text)
    except SyntaxError as e:
        msg("[!] После патча синтаксис сломался (" + str(e) + ") — файл НЕ изменён.")
        msg("    Пришлите сам i3_python.py, поправлю вручную.")
        return 1

    with open(target, "w", encoding="utf-8") as f:
        f.write(text)

    for c in changes:
        msg("[+] " + c)
    msg("[OK] Патч применён (" + str(len(changes)) + " замена(ы)).")
    msg("     Теперь запустите установку заново, БЕЗ sudo:")
    msg("     python3 i3_python.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
