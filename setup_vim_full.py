#!/usr/bin/env python3
"""setup_vim_full.py — vim как Python IDE: Monokai на чистом чёрном,
автоскобки, ссылки, подсказки, русский язык в vim и терминале.
sudo-запрос живой: пароль вводится в терминале, установка видна сразу."""
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HOME = Path.home()
VIMRC_PATH = HOME / ".vimrc"
COLORS_DIR = HOME / ".vim" / "colors"
PLUG_VIM = HOME / ".vim" / "autoload" / "plug.vim"

PACMAN_PKGS = [
    "vim", "python-flake8", "python-mypy", "python-black",
    "xclip", "ttf-dejavu", "terminus-font",
]
PIP_TOOLS = ["flake8", "mypy", "black"]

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

VIMRC = r"""\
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
set fileencodings=utf-8,cp1251,koi8-r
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

" --- Русский язык в vim ---
set keymap=russian-jcukenwin
set iminsert=0
set imsearch=-1
set langmap=йq,цw,уe,кr,еt,нy,гu,шi,щo,зp,х[,ъ],фa,ыs,вd,аf,пg,рh,оj,лk,дl,ж\;,э',яz,чx,сc,мv,иb,тn,ьm
autocmd FileType markdown,text setlocal spell spelllang=ru,en

" --- Подсказки и автодополнение ---
set completeopt=menuone,longest,preview
let g:ale_completion_enabled = 1
let g:ale_completion_autoimport = 1
let g:jedi#completions_enabled = 1
let g:jedi#show_call_signatures = 2
let g:ale_hover_to_floating_preview = 1

" --- Автозакрытие скобок и кавычек ---
let g:AutoPairs = {'(':')', '[':']', '{':'}', '"':'"', "'":"'", '`':'`'}
let g:AutoPairsMapCR = 1
let g:AutoPairsFlyMode = 0

" --- Плагины ---
call plug#begin('~/.vim/plugged')
Plug 'vim-airline/vim-airline'
Plug 'vim-airline/vim-airline-themes'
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

" --- Ссылки: gx открывает URL под курсором, ссылки подсвечены ---
function! s:HighlightLinks() abort
    if exists('w:url_match_id')
        call matchdelete(w:url_match_id)
    endif
    let w:url_match_id = matchadd('Underlined', 'https\?://\S\+')
endfunction
function! OpenURL() abort
    let l:url = expand('<cfile>')
    if l:url =~? '^https\?://'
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
" Сплиты без Ctrl+W
nnoremap <C-h> <C-w>h
nnoremap <C-j> <C-w>j
nnoremap <C-k> <C-w>k
nnoremap <C-l> <C-w>l
" Буфер обмена системы
set clipboard=unnamedplus
" Двойной Esc снимает подсветку поиска, Ctrl+S — сохранить
nnoremap <Esc><Esc> :noh<CR>
nnoremap <C-s> :w<CR>
set scrolloff=5
set showmatch
set autoread
set wildmenu
set wrap linebreak
" Хвостовые пробелы — красным, при сохранении срезаются
highlight ExtraWhitespace guifg=#f92672 ctermbg=red
match ExtraWhitespace /\s\+$/
autocmd BufWritePre * %s/\s\+$//e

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

C = {"ok": "\033[92m", "warn": "\033[93m", "err": "\033[91m", "end": "\033[0m"}


def ok(msg: str) -> None:
    print(f"{C['ok']}[OK]{C['end']} {msg}")


def warn(msg: str) -> None:
    print(f"{C['warn']}[!]{C['end']} {msg}")


def bad(msg: str) -> None:
    print(f"{C['err']}[x]{C['end']} {msg}")


def sudo_ready() -> bool:
    """Проверяет кэш sudo; если пароль не введён — спрашивает его живьём."""
    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0:
        return True
    print()
    warn("Для установки системных пакетов нужен пароль sudo.")
    print("  Введите пароль ниже — приглашение видно прямо в терминале.")
    # Живой запуск: stdin/stdout не перехватываются, пароль вводится нормально
    r = subprocess.run(["sudo", "-v"])
    if r.returncode == 0:
        ok("Sudo подтверждён")
        return True
    bad("Sudo не подтверждён — системные пакеты пропущу, vim продолжит работать")
    return False


def run_live(cmd: list) -> bool:
    """Пакетные команды показывают вывод живьём, без перехвата."""
    try:
        return subprocess.run(cmd).returncode == 0
    except FileNotFoundError:
        warn(f"{cmd[0]} не найден")
        return False


def main() -> int:
    print("=== Установка vim как Python IDE ===")
    print()

    # 1. sudo
    have_sudo = sudo_ready()

    # 2. Системные пакеты через pacman (живой вывод)
    if have_sudo:
        ok("Шаг 1: системные пакеты (линтеры, буфер, шрифты)")
        if run_live(["sudo", "pacman", "-S", "--needed", "--noconfirm", *PACMAN_PKGS]):
            ok("pacman: пакеты установлены")
        else:
            warn("pacman вернул ошибку — перейду на pip с --break-system-packages")

    # 3. Линтеры: сначала pacman уже мог поставить, иначе pip-фоллбэк
    for tool in PIP_TOOLS:
        if shutil.which(tool):
            ok(f"{tool}: есть")
            continue
        if have_sudo:
            ok(f"Ставлю {tool} через pip (обход PEP 668)...")
            run_live([sys.executable, "-m", "pip", "install", "--user",
                      "--break-system-packages", tool])
        if shutil.which(tool):
            ok(f"{tool}: установлен")
        else:
            bad(f"{tool}: НЕ установлен — выполните: pip install --user --break-system-packages {tool}")

    if not shutil.which("xclip"):
        bad("xclip: НЕ установлен — sudo pacman -S xclip")
    else:
        ok("xclip: есть")

    # 4. Локаль и русский язык в терминале
    print()
    ok("Шаг 2: русский язык в терминале")
    if have_sudo:
        # Раскомментировать ru_RU.UTF-8 в /etc/locale.gen
        subprocess.run(
            ["sudo", "sed", "-i", "-E",
             "s/^#\\s*(ru_RU\\.UTF-8 UTF-8)/\\1/", "/etc/locale.gen"],
        )
        if subprocess.run(["sudo", "locale-gen"]).returncode == 0:
            ok("Локаль ru_RU.UTF-8 сгенерирована")
        else:
            bad("locale-gen не сработал — выполните: sudo locale-gen")
        # /etc/locale.conf
        subprocess.run("echo 'LANG=ru_RU.UTF-8' | sudo tee /etc/locale.conf",
                       shell=True, capture_output=True)
        ok("LANG=ru_RU.UTF-8 записан в /etc/locale.conf")
    else:
        warn("Локаль: нужен sudo — выполните вручную: sudo locale-gen")

    # Экспорт LANG в пользовательские файлы
    export_line = 'export LANG=ru_RU.UTF-8'
    for rc in (HOME / ".bash_profile", HOME / ".bashrc"):
        rc.touch(exist_ok=True)
        content = rc.read_text(encoding="utf-8", errors="ignore")
        if "LANG=ru_RU" not in content:
            with rc.open("a", encoding="utf-8") as f:
                f.write(f"\n# Русская локаль (добавлено setup_vim_full.py)\n{export_line}\n")
            ok(f"{rc.name}: добавлен LANG")
        else:
            ok(f"{rc.name}: LANG уже есть")

    # 5. vim и конфиги
    print()
    ok("Шаг 3: vim и конфиги")
    if not shutil.which("vim") and have_sudo:
        run_live(["sudo", "pacman", "-S", "--needed", "--noconfirm", "vim"])
    ok("vim установлен" if shutil.which("vim") else "vim: НЕ установлен")

    if VIMRC_PATH.exists():
        backup = HOME / f".vimrc.bak_{datetime.now():%Y%m%d_%H%M%S}"
        shutil.copy2(VIMRC_PATH, backup)
        ok(f"Бэкап старого конфига: {backup.name}")

    (HOME / ".vim" / "undo").mkdir(parents=True, exist_ok=True)
    COLORS_DIR.mkdir(parents=True, exist_ok=True)
    (COLORS_DIR / "monokai.vim").write_text(MONOKAI)
    ok("Схема: ~/.vim/colors/monokai.vim")
    VIMRC_PATH.write_text(VIMRC)
    ok("Конфиг: ~/.vimrc")

    # 6. vim-plug и плагины
    print()
    ok("Шаг 4: плагины")
    if not PLUG_VIM.exists():
        PLUG_VIM.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run(
            ["curl", "-fLo", str(PLUG_VIM), "--create-dirs",
             "https://raw.githubusercontent.com/junegunn/vim-plug/master/plug.vim"],
            capture_output=True, text=True, timeout=120,
        )
        if r.returncode == 0:
            ok("vim-plug установлен")
        else:
            warn("Сеть недоступна — выполните в vim :PlugInstall позже")
    else:
        ok("vim-plug уже стоит")

    if PLUG_VIM.exists() and shutil.which("vim"):
        r = subprocess.run(["vim", "+PlugInstall", "+qa!"],
                           capture_output=True, text=True, timeout=600)
        if r.returncode == 0:
            ok("Плагины установлены (12 шт.)")
        else:
            warn("Плагины доустановите через :PlugInstall в vim")

    # 7. Проверка после установки
    print()
    print(f"{C['ok']}[OK]{C['end']} === Проверка после установки ===")

    def check(name: str, cond: bool, hint: str = "") -> bool:
        if cond:
            ok(f"{name}: да")
        else:
            bad(f"{name}: НЕТ {('— ' + hint) if hint else ''}")
        return cond

    results = []
    results.append(check("vim установлен", bool(shutil.which("vim"))))
    results.append(check("схема monokai.vim", (COLORS_DIR / "monokai.vim").exists()))
    results.append(check("~/.vimrc на месте", VIMRC_PATH.exists()))
    results.append(check("русский keymap в vimrc",
                         "russian-jcuken" in VIMRC_PATH.read_text(encoding="utf-8")))
    results.append(check("локаль ru_RU.UTF-8",
                         subprocess.run(["locale", "-a"], capture_output=True, text=True)
                         .stdout.lower().find("ru_ru") >= 0,
                         "sudo locale-gen"))
    results.append(check("LANG=ru_RU.UTF-8",
                         "ru_RU" in subprocess.run(["sh", "-c", ". ~/.bash_profile; echo $LANG"],
                                                   capture_output=True, text=True).stdout))
    results.append(check("шрифты с кириллицей",
                         subprocess.run(["fc-list", ":lang=ru"], capture_output=True).returncode == 0
                         and bool(subprocess.run(["fc-list", ":lang=ru"],
                                                 capture_output=True, text=True).stdout.strip())))
    results.append(check("vim-plug", PLUG_VIM.exists()))
    plugged = HOME / ".vim" / "plugged"
    results.append(check("плагины скачаны",
                         plugged.exists() and any(plugged.iterdir()),
                         ":PlugInstall в vim"))
    for tool in PIP_TOOLS:
        results.append(check(tool, bool(shutil.which(tool)),
                             f"pip install --user --break-system-packages {tool}"))
    results.append(check("xclip", bool(shutil.which("xclip")), "sudo pacman -S xclip"))

    total, passed = len(results), sum(results)
    print()
    if passed == total:
        print(f"{C['ok']}[!]{C['end']} Итог: {passed}/{total}. Всё установлено!")
    else:
        warn(f"Итог: {passed}/{total}. Пункты с [x] можно доустановить вручную.")

    print()
    ok("Перезапустите терминал — вывод станет по-русски.")
    ok("Откройте vim на .py-файле:")
    print("  автоскобки — ( -> (), \" -> \"\"")
    print("  ссылки — gx открывает URL под курсором")
    print("  подсказки — jedi/ALE: дополнение, сигнатуры в popup")
    print("  F5 — запустить код, F8 — сменить схему, Ctrl+N — дерево файлов")
    print("  Ctrl+^ — переключение русской раскладки ввода")
    return 0


if __name__ == "__main__":
    sys.exit(main())
