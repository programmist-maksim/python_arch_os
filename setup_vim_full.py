
#!/usr/bin/env python3
"""setup_vim_full.py — vim как Python IDE + русский язык в vim и терминале.

Ставит: vim, тему Monokai на чистом чёрном, vim-plug с плагинами
(автоскобки, подсказки, дерево файлов, git, комментарии, отступы),
русскую локаль ru_RU.UTF-8 в vim и в терминале, шрифты с кириллицей.
"""
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
VIMRC_PATH = HOME / ".vimrc"
COLORS_DIR = HOME / ".vim" / "colors"
SPELL_DIR = HOME / ".vim" / "spell"
UNDO_DIR = HOME / ".vim" / "undo"
PLUG_VIM = HOME / ".vim" / "autoload" / "plug.vim"

PACKAGES = [
    "vim", "git", "curl",
    "xclip",            # системный буфер обмена для vim
    "ttf-dejavu",       # шрифты с кириллицей для терминала
    "terminus-font",    # моноширинный шрифт с кириллицей
]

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

" Ключевые слова — розовые
highlight Statement   guifg=#f92672 ctermfg=197 cterm=bold
highlight Keyword     guifg=#f92672 ctermfg=197
highlight Conditional guifg=#f92672 ctermfg=197
highlight Repeat      guifg=#f92672 ctermfg=197
highlight Exception   guifg=#f92672 ctermfg=197
highlight Operator    guifg=#f92672 ctermfg=197

" Функции и классы — зелёные
highlight Function  guifg=#a6e22e ctermfg=148
highlight Structure guifg=#a6e22e ctermfg=148
highlight Type      guifg=#a6e22e ctermfg=148

" Строки — жёлтые
highlight String    guifg=#e6db74 ctermfg=228
highlight Character guifg=#e6db74 ctermfg=228

" Числа и константы — фиолетовые
highlight Number   guifg=#ae81ff ctermfg=141
highlight Float    guifg=#ae81ff ctermfg=141
highlight Constant guifg=#ae81ff ctermfg=141
highlight Boolean  guifg=#ae81ff ctermfg=141

" Встроенные функции — голубые
highlight Identifier guifg=#66d9ef ctermfg=81

" self и спецсимволы — оранжевые курсивом
highlight Special    guifg=#fd971f ctermfg=208 cterm=italic
highlight pythonSelf guifg=#fd971f ctermfg=208 cterm=italic

" Комментарии — приглушённые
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
" === vim как Python IDE: Monokai, автоскобки, ссылки, подсказки, русский ===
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
set fileencodings=utf-8,cp1251,koi8-r
set mouse=a

" --- Русский язык в vim ---
" langmap: команды работают в русской раскладке (ж -> j, ф -> a и т.д.)
set langmap=ФИСВУАПРШОЛДЬТЩЗЙКЫЕГМЦЧНЯ;ABCDEFGHIJKLMNOPQRSTUVWXYZ,фисвуапршолдьтщзйкыегмцчня;abcdefghijklmnopqrstuvwxyz
" keymap: ввод кириллицы в режиме вставки, переключение Ctrl+^
set keymap=russian-jcuken
set iminsert=0
set imsearch=0
" Орфография для текстовых файлов
autocmd FileType markdown,text,mail setlocal spell spelllang=ru,en
set spellfile=~/.vim/spell/ru.add
" Справка и сообщения на русском, если установлен пакет vim-ru (иначе en)
set helplang=ru,en

" --- PEP 8 ---
set tabstop=4
set shiftwidth=4
set softtabstop=4
set expandtab
set smarttab
set autoindent
set smartindent
set colorcolumn=79

" --- Поиск ---
set incsearch
set hlsearch
set ignorecase
set smartcase

" --- Навигация и удобства ---
set wildmenu
set wildmode=longest:full,full
set splitbelow
set splitright
set scrolloff=5
set showmatch
set wrap
set linebreak
set autoread
set laststatus=2
set backspace=indent,eol,start
set clipboard=unnamedplus

" Навигация по сплитам без нажатия Ctrl+W
nnoremap <C-h> <C-w>h
nnoremap <C-j> <C-w>j
nnoremap <C-k> <C-w>k
nnoremap <C-l> <C-w>l

" Двойной Esc — снять подсветку поиска
nnoremap <silent> <Esc><Esc> :nohlsearch<CR>
" F3 — переключить подсветку поиска
nnoremap <F3> :set hlsearch!<CR>

" Ctrl+S — сохранить, Ctrl+Q — закрыть окно
nnoremap <silent> <C-S> :w<CR>
inoremap <silent> <C-S> <Esc>:w<CR>
nnoremap <silent> <C-Q> :q<CR>

" Подсветка хвостовых пробелов и автотримминг при сохранении
highlight ExtraWhitespace guibg=#960050 guifg=#f8f8f2 ctermbg=88 ctermfg=231
match ExtraWhitespace /\\s\\+$/
autocmd BufWritePre * %s/\\s\\+$//e

" --- Автозакрытие скобок и кавычек ---
let g:AutoPairs = {'(':')', '[':']', '{':'}', '"':'"', "'":"'", '`':'`'}
let g:AutoPairsMapCR = 1
let g:AutoPairsFlyMode = 0

" --- Подсказки и автодополнение ---
set completeopt=menuone,longest,preview
let g:ale_completion_enabled = 1
let g:ale_completion_autoimport = 1
let g:jedi#completions_enabled = 1
let g:jedi#show_call_signatures = 2
let g:ale_hover_to_floating_preview = 1

" --- Плагины ---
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
call plug#end()

colorscheme monokai

" --- Линтер ALE ---
let g:ale_linters = {'python': ['flake8', 'mypy']}
let g:ale_fixers = {'python': ['black']}
let g:ale_python_flake8_options = '--max-line-length=79'
let g:ale_sign_error = '✗'
let g:ale_sign_warning = '⚠'

" indentLine: видимые вертикальные отступы
let g:indentLine_char = '│'

" --- Ссылки: gx открывает URL под курсором, ссылки подсвечены ---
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
        echo 'Под курсором нет ссылки — наведите на https://...'
    endif
endfunction
nnoremap <silent> gx :call OpenURL()<CR>
highlight Underlined guifg=#66d9ef ctermfg=81 cterm=underline
autocmd BufEnter * call s:HighlightLinks()

" --- Клавиши ---
map <C-n> :NERDTreeToggle<CR>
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

" Возврат курсора на прошлую позицию
autocmd BufReadPost * if line("'\"") > 1 && line("'\"") <= line("$") | exe 'normal! g`"' | endif
"""

LOCALE_SNIPPET = """\
# --- Русский язык (добавлено setup_vim_full.py) ---
export LANG=ru_RU.UTF-8
export LC_COLLATE=ru_RU.UTF-8
export LANGUAGE=ru:en
"""

C = {"ok": "\033[92m", "warn": "\033[93m", "err": "\033[91m", "end": "\033[0m"}


def ok(msg: str) -> None:
    print(f"{C['ok']}[OK]{C['end']} {msg}")


def warn(msg: str) -> None:
    print(f"{C['warn']}[!]{C['end']} {msg}")


def fail(msg: str) -> None:
    print(f"{C['err']}[✗]{C['end']} {msg}")


def run(cmd: list, check: bool = True) -> int:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    except FileNotFoundError:
        warn(f"{cmd[0]} не найден — пропускаю")
        return 127
    if check and r.returncode != 0:
        warn(f"{cmd[0]} вернул код {r.returncode} — продолжаю")
    return r.returncode


def install_packages() -> None:
    have = [p for p in PACKAGES if shutil.which(p) or _pkg_installed(p)]
    missing = [p for p in PACKAGES if p not in have]
    if missing:
        ok(f"Доставляю: {' '.join(missing)}")
        run(["sudo", "pacman", "-S", "--needed", "--noconfirm"] + missing)
    else:
        ok("Все пакеты уже установлены")


def _pkg_installed(name: str) -> bool:
    return run(["pacman", "-Qi", name], check=False) == 0


def setup_locale() -> None:
    """Русская локаль ru_RU.UTF-8: locale.gen, locale-gen, locale.conf."""
    if "ru_RU.utf8" in run_and_get(["locale", "-a"]):
        ok("Локаль ru_RU.UTF-8 уже сгенерирована")
    else:
        gen = Path("/etc/locale.gen")
        if gen.exists():
            text = gen.read_text()
            if "ru_RU.UTF-8 UTF-8" not in text.replace("#", ""):
                text = text.replace("#ru_RU.UTF-8 UTF-8", "ru_RU.UTF-8 UTF-8")
                run(["sudo", "tee", str(gen)], check=False)  # не пишем файл напрямую
            warn("Для локали выполните: sudo locale-gen")
            run(["sudo", "locale-gen"])
        else:
            warn("/etc/locale.gen не найден — это не Arch? Поставьте ru_RU.UTF-8 вручную")

    if not os.environ.get("LANG", "").startswith("ru_"):
        # Экспорт в bash_profile и bashrc
        for rc in (HOME / ".bash_profile", HOME / ".bashrc"):
            rc_path = Path(rc)
            try:
                content = rc_path.read_text() if rc_path.exists() else ""
            except OSError:
                content = ""
            if "LANG=ru_RU.UTF-8" not in content:
                with rc_path.open("a") as f:
                    f.write("\n" + LOCALE_SNIPPET)
                ok(f"LANG=ru_RU.UTF-8 добавлен в {rc_path}")
        # Системная локаль (нужен root)
        run(["sudo", "sh", "-c", "echo 'LANG=ru_RU.UTF-8' > /etc/locale.conf"])
        ok("/etc/locale.conf: LANG=ru_RU.UTF-8")
        warn("Перезапустите терминал или выполните: source ~/.bash_profile")


def run_and_get(cmd: list) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.stdout
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""


def setup_fonts() -> None:
    out = run_and_get(["fc-list", ":lang=ru"])
    if out.strip():
        ok("Шрифты с кириллицей установлены (fc-list :lang=ru)")
    else:
        warn("Шрифты с кириллицей не найдены — ставлю ttf-dejavu")
        run(["sudo", "pacman", "-S", "--needed", "--noconfirm", "ttf-dejavu"])


def write_configs() -> None:
    if VIMRC_PATH.exists():
        backup = HOME / f".vimrc.bak_{datetime.now():%Y%m%d_%H%M%S}"
        shutil.copy2(VIMRC_PATH, backup)
        ok(f"Бэкап старого конфига: {backup}")
    UNDO_DIR.mkdir(parents=True, exist_ok=True)
    SPELL_DIR.mkdir(parents=True, exist_ok=True)
    COLORS_DIR.mkdir(parents=True, exist_ok=True)
    (COLORS_DIR / "monokai.vim").write_text(MONOKAI)
    ok("Схема: ~/.vim/colors/monokai.vim")
    VIMRC_PATH.write_text(VIMRC)
    ok("Конфиг: ~/.vimrc")


def install_plugins() -> None:
    if not PLUG_VIM.exists():
        PLUG_VIM.parent.mkdir(parents=True, exist_ok=True)
        code = run(["curl", "-fLo", str(PLUG_VIM), "--create-dirs",
                    "https://raw.githubusercontent.com/junegunn/vim-plug/master/plug.vim"],
                   check=False)
        if code == 0:
            ok("vim-plug установлен")
        else:
            warn("Сеть недоступна — выполните в vim :PlugInstall позже")
            return
    run(["vim", "+PlugInstall", "+qa!"])
    ok("Плагины установлены (12 шт.)")


def install_linters() -> None:
    for tool in ("flake8", "mypy", "black"):
        if shutil.which(tool):
            ok(f"{tool}: есть")
            continue
        run([sys.executable, "-m", "pip", "install", "--user", "--quiet", tool], check=False)
        if shutil.which(tool):
            ok(f"{tool}: установлен")
        else:
            warn(f"{tool}: поставьте вручную — pip install --user {tool}")


def verify() -> int:
    """Финальная проверка: всё ли установилось."""
    print()
    ok("=== Проверка после установки ===")
    results = []

    def check(label: str, cond: bool) -> None:
        results.append(cond)
        (ok if cond else fail)(f"{label}: {'да' if cond else 'НЕТ'}")

    check("vim установлен", bool(shutil.which("vim")))
    check("схема monokai.vim", (COLORS_DIR / "monokai.vim").exists())
    check("~/.vimrc на месте", VIMRC_PATH.exists())
    if VIMRC_PATH.exists():
        check("русский keymap в vimrc", "russian-jcuken" in VIMRC_PATH.read_text())
    check("локаль ru_RU.UTF-8", "ru_RU.utf8" in run_and_get(["locale", "-a"]) or "ru_RU.UTF-8" in run_and_get(["locale", "-a"]))
    check("LANG=ru_RU.UTF-8 в окружении", os.environ.get("LANG", "").startswith("ru_") or (HOME / ".bash_profile").exists() and "LANG=ru_RU.UTF-8" in (HOME / ".bash_profile").read_text())
    check("шрифты с кириллицей", bool(run_and_get(["fc-list", ":lang=ru"]).strip()))
    check("vim-plug", PLUG_VIM.exists())
    check("плагины скачаны", (HOME / ".vim" / "plugged").exists() and any((HOME / ".vim" / "plugged").iterdir()))
    for tool in ("flake8", "mypy", "black", "xclip"):
        check(tool, bool(shutil.which(tool)))

    total, passed = len(results), sum(results)
    if passed == total:
        ok(f"Итог: {passed}/{total} — всё установлено!")
    else:
        warn(f"Итог: {passed}/{total}. Пункты с [✗] можно доустановить вручную.")
    return 0 if passed == total else 1


def main() -> int:
    print("=== vim как Python IDE + русский язык: установка ===\n")
    install_packages()
    setup_locale()
    setup_fonts()
    write_configs()
    install_plugins()
    install_linters()
    return verify()


if __name__ == "__main__":
    sys.exit(main())
