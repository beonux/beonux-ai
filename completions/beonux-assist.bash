# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
# Written by scripts/pages.py.
_beonux_assist() {
    local words
    COMPREPLY=()
    case ${COMP_WORDS[1]} in
    ask) words='-h --help --json' ;;
    suggest) words='-h --help --json' ;;
    parts) words='-h --help' ;;
    policy) words='-h --help --allow-read --allow-write --exclude' ;;
    setup) words='-h --help --url --sha256 --yes --force --window' ;;
    *) words='ask suggest parts policy setup -h --help --version' ;;
    esac
    [ "$COMP_CWORD" -gt 1 ] || words='ask suggest parts policy setup -h --help --version'
    mapfile -t COMPREPLY < <(compgen -W "$words" -- "${COMP_WORDS[COMP_CWORD]}")
}
complete -F _beonux_assist beonux-assist
