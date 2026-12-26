#!/usr/bin/env python3
"""setup_vim_full.py — vim как Python IDE: Monokai на чёрном фоне,
автоскобки, ссылки, подсказки, русский язык в vim и терминале.
Устанавливает всё и проверяет результат. Повторный запуск безопасен."""
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
VIMRC_PATH = HOME / ".vimrc"
COLORS_DIR = HOME / ".vim" / "colors"
PLUG_VIM = HOME / ".vim" / "autoload" / "plug.vim"
PLUGGED = HOME / ".vim" / "plugged"

USE_RU = os.environ.get("LANG", "").lower().startswith("ru_ru")

C = {"ok": "\033[92m", "warn": "\033[93m", "err": "\033[91m", "end": "\033[0m"}


def tr(ru: str, lat: str) -> str:
    """Русский вывод, если локаль уже активна; иначе транслит."""
    return ru if USE_RU else lat


def ok(msg: str) -> None:
    print(f"{C['ok']}[OK]{C['end']} {msg}")


def warn(msg: str) -> None:
    print(f"{C['warn']}[!]{C['end']} {msg}")


def fail(msg: str) -> None:
    print(f"{C['err']}[x]{C['end']} {msg}")


def run(cmd, check=True, timeout=900, **kw):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kw)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        if check:
            warn(f"{cmd[0] if cmd else '?'}: не удалось выполнить")
        return None
    if check and r.returncode != 0:
        warn(f"{cmd[0]} вернул код {r.returncode}")
    return r


def pacman(pkgs) -> bool:
    if not shutil.which("pacman"):
        return False
    r = run(["sudo", "pacman", "-S", "--needed", "--noconfirm", *pkgs], check=False)
    return bool(r and r.returncode == 0)


MONOKAI = """\
" Monokai на чистом чёрном фоне
set background=dark
highlight clear
if exists("syntax_on")
    syntax reset
endif
let g:colors_name = "monokai"

highlight Normal       guifg=#f8f8f2 guibg=#000000 ctermfg=231 ctermbg=NONE
highlight CursorLine   guibg=#1a1a17 ctermbg=234
highlight CursorLineNr guifg=#f8f8f2 guibg=NONE cterm=bold
highlight LineNr       guifg=#75715e ctermfg=241
highlight NonText      guifg=#465457 ctermfg=60

highlight Statement   guifg=#f92672 ctermfg=197 cterm=bold
highlight Keyword     guifg=#f92672 ctermfg=197
highlight Conditional guifg=#f92672 ctermfg=197
highlight Repeat      guifg=#f92672 ctermfg=197
highlight Exception   guifg=#f92672 ctermfg=197
highlight Operator    guifg=#f92672 ctermfg=197

highlight Function  guifg=#a6e22e ctermfg=148
highlight Structure guifg=#a6e22e ctermfg=148
highlight Type      guifg=#a6e22e ctermfg=148

highlight String    guifg=#e6db74 ctermfg=228
highlight Character guifg=#e6db74 ctermfg=228

highlight Number   guifg=#ae81ff ctermfg=141
highlight Float    guifg=#ae81ff ctermfg=141
highlight Constant guifg=#ae81ff ctermfg=141
highlight Boolean  guifg=#ae81ff ctermfg=141

highlight Identifier guifg=#66d9ef ctermfg=81

highlight Special    guifg=#fd971f ctermfg=208 cterm=italic
highlight pythonSelf guifg=#fd971f ctermfg=208 cterm=italic

highlight Comment guifg=#75715e ctermfg=241 cterm=italic
highlight Todo    guifg=#fd971f ctermbg=NONE cterm=bold

highlight PreProc   guifg=#fd971f ctermfg=208
highlight Delimiter guifg=#f8f8f2 ctermfg=231
highlight Error     guifg=#f8f8f2 guibg=#960050 ctermfg=231 ctermbg=88
highlight StatusLine   guifg=#f8f8f2 guibg=#49483e ctermfg=231 ctermbg=239
highlight StatusLineNC guifg=#75715e guibg=#2d2d28 ctermfg=241 ctermbg=236
highlight Pmenu    guifg=#f8f8f2 guibg=#2d2d28
highlight PmenuSel guifg=#000000 guibg=#a6e22e
highlight Visual   guibg=#49483e ctermbg=239
"""

VIMRC = """\
" === vim как Python IDE: Monokai на чёрном, автоскобки, ссылки, подсказки ===
set nocompatible
filetype plugin indent on
syntax enable

set termguicolors
set background=dark
set cursorline
set number
set relativenumber
set noswapfile
set undofile
set undodir=~/.vim/undo
set encoding=utf-8
set mouse=a

" PEP 8
set tabstop=4
set shiftwidth=4
set softtabstop=4
set expandtab
set autoindent
set colorcolumn=79

" Поиск
set incsearch
set hlsearch
set ignorecase
set smartcase

" Русский язык: команды в русской раскладке + ввод кириллицы по Ctrl+^
set langmap=ФИСВУАПРШОЛДЬТЩЗЙКЫЕГМЦЧНЯ;ABCDEFGHIJKLMNOPQRSTUVWXYZ, фисвуапршолдьтщзйкыегмцчня;abcdefghijklmnopqrstuvwxyz
set keymap=russian-jcukenwin
set iminsert=0
set imsearch=0
set helplang=ru,en
set fileencodings=utf-8,cp1251,koi8-r
set spelllang=ru,en

" Подсказки и автодополнение
set completeopt=menuone,longest,preview
let g:ale_completion_enabled = 1
let g:ale_completion_autoimport = 1
let g:jedi#completions_enabled = 1
let g:jedi#show_call_signatures = 2
let g:ale_hover_to_floating_preview = 1

" Автозакрытие скобок и кавычек
let g:AutoPairs = {'(':')', '[':']', '{':'}', '"':'"', "'":"'", '`':'`'}
let g:AutoPairsMapCR = 1
let g:AutoPairsFlyMode = 0

" Плагины
call plug#begin('~/.vim/plugged')
Plug 'vim-airline/vim-airline'
Plug 'airblade/vim-gitgutter'
Plug 'scrooloose/nerdtree'
Plug 'davidhalter/jedi-vim'
Plug 'dense-analysis/ale'
Plug 'sheerun/vim-polyglot'
Plug 'jiangmiao/auto-pairs'
Plug 'tpope/vim-surround'
Plug 'tpope/vim-commentary'
Plug 'tpope/vim-fugitive'
Plug 'Yggdroot/indentLine'
Plug 'vim-airline/vim-airline-themes'
call plug#end()

colorscheme monokai

" Линтер ALE
let g:ale_linters = {'python': ['flake8', 'mypy']}
let g:ale_fixers = {'python': ['black']}
let g:ale_python_flake8_options = '--max-line-length=79'
let g:ale_sign_error = '✗'
let g:ale_sign_warning = '⚠'

" Ссылки: gx открывает URL под курсором, ссылки подсвечены
function! s:HighlightLinks() abort
    if exists('w:url_match_id')
        call matchdelete(w:url_match_id)
    endif
    let w:url_match_id = matchadd('Underlined', 'https\\?://\\S\\+')
endfunction
function! OpenURL() abort
    let l:url = expand('<cfile>')
    if l:url =~? '^https\\?://'
        call system('xdg-open ' . shellescape(l:url) . ' > /dev/null 2>&1 &')
        echo 'Открываю ' . l:url
    else
        echo 'Под курсором нет ссылки'
    endif
endfunction
nnoremap <silent> gx :call OpenURL()<CR>
highlight Underlined guifg=#66d9ef ctermfg=81 cterm=underline
autocmd BufEnter * call s:HighlightLinks()

" Навигация и удобства
map <C-n> :NERDTreeToggle<CR>
nnoremap <C-h> <C-w>h
nnoremap <C-j> <C-w>j
nnoremap <C-k> <C-w>k
nnoremap <C-l> <C-w>l
nnoremap <C-s> :w<CR>
nnoremap <C-q> :q<CR>
nnoremap <silent> <Esc><Esc> :nohlsearch<CR>
set scrolloff=5
set wildmenu
set showmatch
set wrap linebreak
set clipboard=unnamedplus

" Хвостовые пробелы: подсветка и срез при сохранении
highlight ExtraWhitespace guibg=#960050 ctermbg=88
match ExtraWhitespace /\\s\\+$/
autocmd BufWritePre * %s/\\s\\+$//e

autocmd FileType python map <F5> :w<CR>:!python3 %<CR>

" Смена схемы по F8: Monokai <-> Slate (обе на чёрном)
let g:themes = ['monokai', 'slate']
let g:theme_i = 0
function! NextTheme()
    let g:theme_i = (g:theme_i + 1) % len(g:themes)
    execute 'colorscheme ' . g:themes[g:theme_i]
    highlight Normal guibg=#000000 ctermbg=NONE
    echo 'Тема: ' . g:themes[g:theme_i]
endfunction
nnoremap <F8> :call NextTheme()<CR>

autocmd BufReadPost * if line("'\\"") > 1 && line("'\\"") <= line("$") | exe 'normal! g`"' | endif
"""

TOOLS = [
    ("python-flake8", "flake8"),
    ("python-mypy", "mypy"),
    ("python-black", "black"),
    ("xclip", "xclip"),
    ("ttf-dejavu", None),
    ("terminus-font", None),
]


def ensure_tools() -> None:
    ok(tr("Шаг 1: инструменты (линтеры, буфер, шрифты)",
          "Shag 1: instrumenty (lintery, bufer, shrifty)"))
    missing = [pkg for pkg, binname in TOOLS if binname is None or not shutil.which(binname)]
    if missing:
        if pacman(missing):
            ok(tr("pacman: установлены " + ", ".join(missing),
                  "pacman: ustanovleny " + ", ".join(missing)))
        else:
            warn(tr(f"pacman не сработал для: {', '.join(missing)}",
                    f"pacman ne srabotal dlya: {', '.join(missing)}"))
    # pip как запасной путь (Arch: нужен --break-system-packages)
    for _, binname in TOOLS:
        if binname and not shutil.which(binname):
            run([sys.executable, "-m", "pip", "install", "--user", "--quiet",
                 "--break-system-packages", binname], check=False)
    for _, binname in TOOLS:
        if binname and shutil.which(binname):
            ok(f"{binname}: " + tr("есть", "est'"))
        elif binname:
            fail(f"{binname}: " + tr("НЕТ — sudo pacman -S python-" + binname,
                                     "NET — sudo pacman -S python-" + binname))


def ensure_locale() -> None:
    ok(tr("Шаг 2: русский язык в терминале", "Shag 2: russkii yazyk v terminale"))
    locale_gen = Path("/etc/locale.gen")
    if not locale_gen.exists():
        warn(tr("/etc/locale.gen не найден — пропускаю", "/etc/locale.gen ne nayden — propuskayu"))
        return
    txt = locale_gen.read_text()
    if "#ru_RU.UTF-8" in txt and "ru_RU.UTF-8" not in txt.replace("#ru_RU.UTF-8", ""):
        run(["sudo", "sed", "-i", "s/^#\\s*ru_RU.UTF-8/ru_RU.UTF-8/", str(locale_gen)],
            check=False)
        ok(tr("ru_RU.UTF-8 раскомментирована", "ru_RU.UTF-8 raskommentirovana"))
    r = run(["locale", "-a"], check=False)
    if r and "ru_RU.utf8" not in r.stdout.lower():
        run(["sudo", "locale-gen"], check=False)
        ok(tr("локаль сгенерирована", "lokal' sgenerirovana"))
    else:
        ok(tr("локаль ru_RU.UTF-8 уже есть", "lokal' ru_RU.UTF-8 uzhe est'"))
    run(["sudo", "tee", "/etc/locale.conf"],
        check=False, input="LANG=ru_RU.UTF-8\n")
    for rc in (HOME / ".bash_profile", HOME / ".bashrc"):
        content = rc.read_text() if rc.exists() else ""
        if "LANG=ru_RU.UTF-8" not in content:
            rc.write_text(content + "\nexport LANG=ru_RU.UTF-8\n")
            ok(f"{rc.name}: " + tr("добавлен LANG", "dobavlen LANG"))
        else:
            ok(f"{rc.name}: LANG " + tr("уже прописан", "uzhe propisan"))
    if shutil.which("fc-list"):
        r = run(["fc-list", ":lang=ru"], check=False)
        if r and r.stdout.strip():
            ok(tr("шрифты с кириллицей: есть", "shrifty s kirillitsei: est'"))
        else:
            warn(tr("кириллических шрифтов не нашлось", "kirillicheskikh shriftov ne nashlos'"))


def ensure_vim() -> None:
    ok(tr("Шаг 3: vim и конфиги", "Shag 3: vim i konfigi"))
    if shutil.which("vim"):
        ok(tr("vim уже установлен", "vim uzhe ustanovlen"))
    elif not pacman(["vim"]):
        warn(tr("vim не установился — поставьте вручную", "vim ne ustanovilsya — postav'te vruchnuyu"))
    if VIMRC_PATH.exists():
        backup = HOME / f".vimrc.bak_{datetime.now():%Y%m%d_%H%M%S}"
        shutil.copy2(VIMRC_PATH, backup)
        ok(tr(f"бэкап старого конфига: {backup.name}", f"bekap starogo konfiga: {backup.name}"))
    (HOME / ".vim" / "undo").mkdir(parents=True, exist_ok=True)
    COLORS_DIR.mkdir(parents=True, exist_ok=True)
    (COLORS_DIR / "monokai.vim").write_text(MONOKAI)
    ok(tr("схема: ~/.vim/colors/monokai.vim", "shema: ~/.vim/colors/monokai.vim"))
    VIMRC_PATH.write_text(VIMRC)
    ok(tr("конфиг: ~/.vimrc", "konfig: ~/.vimrc"))


def ensure_plugins() -> None:
    ok(tr("Шаг 4: плагины", "Shag 4: plaginy"))
    if not PLUG_VIM.exists():
        PLUG_VIM.parent.mkdir(parents=True, exist_ok=True)
        r = run(["curl", "-fLo", str(PLUG_VIM), "--create-dirs",
                 "https://raw.githubusercontent.com/junegunn/vim-plug/master/plug.vim"],
                check=False)
        if r and r.returncode == 0:
            ok(tr("vim-plug установлен", "vim-plug ustanovlen"))
        else:
            warn(tr("сеть недоступна — потом :PlugInstall в vim",
                    "set' nedostupna — potom :PlugInstall v vim"))
            return
    else:
        ok(tr("vim-plug уже стоит", "vim-plug uzhe stoit"))
    run(["vim", "+PlugInstall", "+qa!"], check=False, timeout=900)
    n = len(list(PLUGGED.iterdir())) if PLUGGED.exists() else 0
    if n:
        ok(tr(f"плагины установлены ({n} шт.)", f"plaginy ustanovleny ({n} sht.)"))
    else:
        warn(tr("плагины не скачались — :PlugInstall в vim позже",
                "plaginy ne skachalis' — :PlugInstall v vim pozzhe"))


def verify() -> int:
    print()
    ok(tr("=== Проверка после установки ===", "=== Proverka posle ustanovki ==="))
    r = run(["locale", "-a"], check=False)
    locale_ok = bool(r and "ru_RU.utf8" in r.stdout.lower())
    conf = Path("/etc/locale.conf")
    lang_ok = os.environ.get("LANG", "").lower().startswith("ru_ru") or \
        (conf.exists() and "ru_RU" in conf.read_text())
    r = run(["fc-list", ":lang=ru"], check=False)
    fonts_ok = bool(r and r.stdout.strip())
    vimrc_txt = VIMRC_PATH.read_text() if VIMRC_PATH.exists() else ""
    plugins_ok = PLUGGED.exists() and any(PLUGGED.iterdir())
    items = [
        (tr("vim установлен", "vim ustanovlen"), bool(shutil.which("vim"))),
        (tr("схема monokai.vim", "shema monokai.vim"), (COLORS_DIR / "monokai.vim").exists()),
        (tr("~/.vimrc на месте", "~/.vimrc na meste"), VIMRC_PATH.exists()),
        (tr("русский keymap в vimrc", "russkii keymap v vimrc"), "jcuken" in vimrc_txt),
        (tr("локаль ru_RU.UTF-8", "lokal' ru_RU.UTF-8"), locale_ok),
        (tr("LANG=ru_RU.UTF-8", "LANG=ru_RU.UTF-8"), lang_ok),
        (tr("шрифты с кириллицей", "shrifty s kirillitsei"), fonts_ok),
        (tr("vim-plug", "vim-plug"), PLUG_VIM.exists()),
        (tr("плагины скачаны", "plaginy skachany"), plugins_ok),
        (tr("flake8", "flake8"), bool(shutil.which("flake8"))),
        (tr("mypy", "mypy"), bool(shutil.which("mypy"))),
        (tr("black", "black"), bool(shutil.which("black"))),
        (tr("xclip", "xclip"), bool(shutil.which("xclip"))),
    ]
    done = 0
    for label, good in items:
        (ok if good else fail)(f"{label}: " + (tr("да", "da") if good else tr("НЕТ", "NET")))
        done += 1 if good else 0
    total = len(items)
    if done == total:
        ok(tr(f"Итог: {done}/{total}. Всё установлено!", f"Itog: {done}/{total}. Vse ustanovleno!"))
    else:
        warn(tr(f"Итог: {done}/{total}. Пункты с [x] доустановите вручную или перезапустите скрипт.",
                f"Itog: {done}/{total}. Punkty s [x] doustanovite vruchnuyu ili perezapustite skript."))
    print()
    ok(tr("Как пользоваться:", "Kak pol'zovat'sya:"))
    print(tr(
        "  F5 — запустить код, F8 — сменить схему, Ctrl+N — дерево файлов",
        "  F5 — zapustit' kod, F8 — smenit'shemu, Ctrl+N — derevo failov"))
    print(tr(
        "  автоскобки: ( -> (), ссылки: gx открывает URL, подсказки: сигнатуры после (",
        "  avtoskobki: ( -> (), ssylki: gx otkryvaet URL, podskazki: signatury posle ("))
    print(tr(
        "  Ctrl+^ — переключение русской раскладки ввода в vim",
        "  Ctrl+^ — pereklyuchenie russkoi raskladki vvoda v vim"))
    if not USE_RU:
        print(tr(
            "  Совет: перезапустите терминал, чтобы русский язык и вывод применились.",
            "  Sovet: perezapustite terminal, chtoby russkii yazyk primenilsya."))
    return 0 if done == total else 1


def main() -> int:
    ensure_tools()
    ensure_locale()
    ensure_vim()
    ensure_plugins()
    return verify()


if __name__ == "__main__":
    sys.exit(main())
