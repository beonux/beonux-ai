# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
# Written by scripts/pages.py.
_beonux_agent() {
    local words
    COMPREPLY=()
    case ${COMP_WORDS[1]} in
    *) words='-h --help --version' ;;
    esac
    [ "$COMP_CWORD" -gt 1 ] || words='-h --help --version'
    mapfile -t COMPREPLY < <(compgen -W "$words" -- "${COMP_WORDS[COMP_CWORD]}")
}
complete -F _beonux_agent beonux-agent
