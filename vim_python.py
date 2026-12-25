#!/usr/bin/env python3

import os
import subprocess
import sys


def run_command(command, check=True):
    """Выполняет команду в оболочке."""
    print(f"Выполняется: {command}")
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    if check and result.returncode != 0:
        print(f"Ошибка при выполнении: {command}")
        print(f"Вывод ошибки: {result.stderr}")
        sys.exit(1)
    return result


def install_packages():
    """Установка базовых пакетов через pacman."""
    print("Установка базовых пакетов (vim, python, pip, git)...")
    run_command("sudo pacman -S --needed vim python python-pip git --noconfirm")


def setup_vundle():
    """Установка и настройка Vundle."""
    vundle_path = os.path.expanduser("~/.vim/bundle/Vundle.vim")
    if not os.path.exists(vundle_path):
        print("Установка Vundle...")
        run_command("git clone https://github.com/VundleVim/Vundle.vim.git ~/.vim/bundle/Vundle.vim")
    else:
        print("Vundle уже установлен.")


def create_vimrc():
    """Создание конфигурации Vim (~/.vimrc)."""
    vimrc_content = '''
" Базовая настройка
set nocompatible
filetype off

" Vundle настройка
set rtp+=~/.vim/bundle/Vundle.vim
call vundle#begin()
Plugin 'VundleVim/Vundle.vim'

" Плагины для Python IDE
Plugin 'vim-python/python-syntax'
Plugin 'tpope/vim-commentary'
Plugin 'scrooloose/nerdtree'
Plugin 'Xuyuanp/nerdtree-git-plugin'
Plugin 'majutsushi/tagbar'
Plugin 'tpope/vim-fugitive'
Plugin 'airblade/vim-gitgutter'
Plugin 'junegunn/goyo.vim'
Plugin 'itchyny/vim-cursorword'
Plugin 'yegappan/grep'

" Автодополнение и IDE‑функции
Plugin 'Valloric/YouCompleteMe'
Plugin 'honza/vim-snippets'

" Визуальные улучшения
Plugin 'morhetz/gruvbox'
Plugin 'ryanoasis/vim-devicons'
Plugin 'vim-airline/vim-airline'
Plugin 'luochen1999/fontsize'

call vundle#end()
filetype plugin indent on

" Тема и цвета
colorscheme gruvbox
set background=dark

" Русский язык
set encoding=utf-8
set langmenu=ru_RU.UTF-8
language messages ru_RU.UTF-8

" Отступы и табуляция
set tabstop=4
set shiftwidth=4
set expandtab
set autoindent
set smartindent

" Поиск
set hlsearch
set incsearch
set ignorecase
set smartcase

" Интерфейс
set number
set relativenumber
set cursorline
set showcmd
set showmode
set wildmenu
set ttimeoutlen=100
set scrolloff=8

" Автоподстановка скобок и кавычек
inoremap " ""<left>
inoremap ' ''<left>
inoremap ( ()<left>
inoremap [ <left>
inoremap { {}<left>
inoremap {<CR> {<CR>}<ESC>O
inoremap {{ {{}<left>
inoremap ;; ;<ESC>

" Python‑специфичные настройки
autocmd FileType python setlocal ts=4 sw=4 sts=4 expandtab
autocmd FileType python setlocal colorcolumn=88
autocmd FileType python setlocal textwidth=88

" Горячие клавиши
map <F2> :NERDTreeToggle<CR>
map <F8> :TagbarToggle<CR>
map <C-p> :Grep<CR>

" Статус‑панель
let g:airline_powerline_fonts = 1
let g:airline_theme='gruvbox'

" YouCompleteMe настройки
let g:ycm_server_python_interpreter = '/usr/bin/python'
let g:ycm_confirm_extra_conf = 0
let g:ycm_add_preview_to_completeopt = 1
let g:ycm_min_num_of_chars_for_completion = 2
let g:ycm_seed_identifiers_with_syntax = 1

" NERDTree настройки
let NERDTreeShowHidden = 1
let NERDTreeIgnore = ['\\.pyc$', '\\__pycache__$']

" Подсветка синтаксиса
syntax on
'''
    with open(os.path.expanduser("~/.vimrc"), "w", encoding="utf-8") as f:
        f.write(vimrc_content)
    print("Создан ~/.vimrc")


def install_vim_plugins():
    """Установка плагинов через Vundle."""
    print("Установка плагинов Vundle...")
    run_command("vim +PluginInstall +qall")


def compile_ycm():
    """Компиляция YouCompleteMe."""
    print("Компиляция YouCompleteMe (может занять несколько минут)...")
    ycm_path = os.path.expanduser("~/.vim/bundle/YouCompleteMe")
    if not os.path.exists(ycm_path):
        print("Ошибка: папка YouCompleteMe не найдена. Сначала установите плагины.")
        sys.exit(1)
    os.chdir(ycm_path)
    run_command("python3 install.py --clang-completer --python-completer")


def setup_python_tools():
    """Установка Python‑инструментов."""
    print("Установка Python‑инструментов (flake8, black, isort, pylint, mypy)...")
    tools = ["flake8", "black", "isort", "pylint", "mypy"]
    for tool in tools:
        run_command(f"pip install --user {tool}")


def create_aliases():
    """Добавление алиасов в .bashrc."""
    aliases = '''
# Алиасы для Python‑разработки
alias vp="vim -c ':Goyo'"
alias vn="vim -c ':NERDTree'"
alias vpy="vim -c ':YcmCompleter GoToDefinition'"
'''
    bashrc_path = os.path.expanduser("~/.bashrc")
    with open(bashrc_path, "a", encoding="utf-8") as f:
        f.write(aliases)
    print("Добавлены алиасы в ~/.bashrc")


def main():
    print("Настройка Vim как Python IDE (python_vim.py)...")

    install_packages()
    setup_vundle()
    create_vimrc()
    install_vim_plugins()
    compile_ycm()
    setup_python_tools()
    create_aliases()

    # Создание структуры проекта
    os.makedirs(os.path.expanduser("~/projects/python_projects"), exist_ok=True)

    print("\nНастройка завершена!")
    print("Используйте:")
    print("  F2 — открыть файловый менеджер (NERDTree)")
    print("  F8 — показать структуру кода (Tagbar)")
    print("  Ctrl+p — поиск по проекту")
    print("  vp — режим фокусировки")
    print("Для обновления плагинов: vim +PluginUpdate +qall")


if __name__ == "__main__":
    main()
