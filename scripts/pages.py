#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Write the manual pages, and what bash, fish and zsh offer on Tab, from the command lines of the two programs.

    scripts/pages.py write    write them into man/ and completions/
    scripts/pages.py check    fail when one of them differs from its program

The commands and options come from the programs. Only the words around them stand here.
"""

from __future__ import annotations

import argparse
import re
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RIGHTS = "SPDX-FileCopyrightText: 2026 Sebastien Rousseau and Beonux contributors\n{0} SPDX-License-Identifier: MIT OR Apache-2.0"
AROUND = {
    "beonux-assist": [
        ("DESCRIPTION", "Beonux AI answers on this computer and sends nothing anywhere. It is off until setup has loaded its model, once and "
         "after a question. What it knows about Beonux itself comes from a sheet of facts and needs no model."),
        ("FILES", "~/.local/share/beonux/models/default.gguf is the model. ~/.config/beonux/ai-policy.json holds what you allowed. "
         "beonux-ai.service, a service of your own account, runs the model."),
        ("EXAMPLES", "beonux-assist ask How do I lock the screen"),
        ("SEE ALSO", "beonux-agent(1), systemctl(1)"),
    ],
    "beonux-agent": [
        ("DESCRIPTION", "An agent that you start, such as Claude Code, starts this program and speaks with it over standard input and output, "
         "by the Model Context Protocol. The agent can see the screen or one window, and click and type, only after Beonux has asked you "
         "and you said yes. Agents are off until you turn them on in System Settings."),
        ("EXAMPLES", "claude mcp add --scope user beonux-screen -- beonux-agent"),
        ("SEE ALSO", "beonux-assist(1)"),
    ],
}


def programs() -> dict[str, argparse.ArgumentParser]:
    """The command line of each program."""
    return {name: runpy.run_path(str(ROOT / "usr/bin" / name))["command_line"]() for name in AROUND}


def commands_of(parser: argparse.ArgumentParser) -> dict[str, tuple[str, argparse.ArgumentParser]]:
    """The commands: what each does, and its own command line."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return {entry.dest: (entry.help, action.choices[entry.dest]) for entry in action._choices_actions}
    return {}


def options_of(parser: argparse.ArgumentParser) -> list[argparse.Action]:
    """The options of a command line."""
    return [action for action in parser._actions if action.option_strings]


def written(text: str) -> str:
    """A text for roff: a dash that can be copied, and no line that begins with a sign of its own."""
    return re.sub(r"(?m)^([.'])", r"\\&\1", text.replace("\\", r"\e").replace("-", r"\-"))


def option_lines(parser: argparse.ArgumentParser) -> list[str]:
    """Each option of a manual page, with its value."""
    lines = []
    for option in options_of(parser):
        value = "" if option.nargs == 0 else " " + ("|".join(option.choices) if option.choices else option.dest.upper())
        lines += [".TP", f"\\fB{written(', '.join(option.option_strings))}\\fR{value}", written(option.help[0].upper() + option.help[1:] + ".")]
    return lines


def command_lines(parser: argparse.ArgumentParser) -> list[str]:
    """Each command of a manual page, with what it is given and its options."""
    lines = []
    for command, (does, own) in commands_of(parser).items():
        given = [action for action in own._actions if not action.option_strings]
        lines += [".SS " + " ".join([command, *(f"\\fI{action.dest}\\fR" for action in given)]), written(does + ".")]
        lines += [written(action.help + ".") for action in given]
        lines += option_lines(own)
    return lines


def manual(name: str, parser: argparse.ArgumentParser) -> str:
    """The manual page."""
    version = re.search(r"[\d.]+$", next(o.version for o in options_of(parser) if hasattr(o, "version")))[0]
    lines = ['.\\" ' + RIGHTS.format('.\\"'), '.\\" Written by scripts/pages.py. Change the program or that script, not this page.',
             f'.TH {name.upper()} 1 2026-12-31 "beonux-ai {version}" "User Commands"', ".SH NAME",
             written(f"{name} - {parser.description.partition(': ')[2]}"), ".SH SYNOPSIS",
             f".B {written(name)}", r"[\fIoptions\fR]" + (r" \fIcommand\fR" if commands_of(parser) else "")]
    around = AROUND[name]
    lines += [f".SH {around[0][0]}", written(around[0][1])]
    lines += [".SH COMMANDS"] * bool(commands_of(parser)) + command_lines(parser)
    lines += [".SH OPTIONS", *option_lines(parser)]
    for title, text in around[1:]:
        lines += [f".SH {title}", written(text)]
    return "\n".join(lines) + "\n"


def bash(name: str, parser: argparse.ArgumentParser) -> str:
    """What bash offers."""
    commands, function = commands_of(parser), "_" + name.replace("-", "_")
    own = " ".join([*commands, *(word for option in options_of(parser) for word in option.option_strings)])
    cases = [f"    {command}) words='{' '.join(word for option in options_of(line) for word in option.option_strings)}' ;;"
             for command, (_, line) in commands.items()]
    return "\n".join([
        "# " + RIGHTS.format("#"), "# Written by scripts/pages.py.", f"{function}() {{", "    local words",
        "    COMPREPLY=()", "    case ${COMP_WORDS[1]} in", *cases, f"    *) words='{own}' ;;", "    esac",
        "    [ \"$COMP_CWORD\" -gt 1 ] || words='" + own + "'",
        '    mapfile -t COMPREPLY < <(compgen -W "$words" -- "${COMP_WORDS[COMP_CWORD]}")', "}",
        f"complete -F {function} {name}", ""])


def quoted(text: str) -> str:
    """A text between single quotes of a shell."""
    return text.replace("'", "")


def fish_option(option: argparse.Action) -> str:
    """One option as fish wants it: its names, its values and what it does."""
    words = " ".join(("-l " if word.startswith("--") else "-s ") + word.lstrip("-") for word in option.option_strings)
    value = " -x" * (option.nargs != 0) + (f" -a '{' '.join(option.choices)}'" if option.choices else "")
    return f"{words}{value} -d '{quoted(option.help)}'"


def fish(name: str, parser: argparse.ArgumentParser) -> str:
    """What fish offers."""
    lines = ["# " + RIGHTS.format("#"), "# Written by scripts/pages.py.", f"complete -c {name} -f"]
    places = [("", parser), *((command, line) for command, (_, line) in commands_of(parser).items())]
    lines += [f"complete -c {name} -n __fish_use_subcommand -a {command} -d '{quoted(does)}'"
              for command, (does, _) in commands_of(parser).items()]
    for command, line in places:
        where = f"'__fish_seen_subcommand_from {command}'" if command else "__fish_use_subcommand"
        lines += [f"complete -c {name} -n {where} {fish_option(option)}" for option in options_of(line)]
    return "\n".join(lines) + "\n"


def zsh(name: str, parser: argparse.ArgumentParser) -> str:
    """What zsh offers."""
    def words(line: argparse.ArgumentParser) -> str:
        """The options of one command line."""
        return " ".join(f"'{word}[{quoted(option.help)}]{'' if option.nargs == 0 else ':value:(' + ' '.join(option.choices or []) + ')'}'"
                        for option in options_of(line) for word in option.option_strings)

    commands = commands_of(parser)
    lines = [f"#compdef {name}", "# " + RIGHTS.format("#"), "# Written by scripts/pages.py."]
    if not commands:
        return "\n".join([*lines, f"_arguments {words(parser)}", ""])
    lines += ["local -a commands=(", *(f"    '{command}:{quoted(does)}'" for command, (does, _) in commands.items()), ")",
              "if (( CURRENT == 2 )); then", "    _describe command commands", f"    _arguments {words(parser)}", "    return", "fi",
              "case $words[2] in", *(f"{command}) _arguments {words(line)} '*:: :' ;;" for command, (_, line) in commands.items()), "esac"]
    return "\n".join(lines) + "\n"


def pages() -> dict[str, str]:
    """Every file by its name."""
    found = {}
    for name, parser in programs().items():
        found |= {f"man/{name}.1": manual(name, parser), f"completions/{name}.bash": bash(name, parser),
                  f"completions/{name}.fish": fish(name, parser), f"completions/_{name}": zsh(name, parser)}
    return found


def main(wish: str) -> int:
    """Write the files, or name each that differs."""
    old = []
    for name, text in pages().items():
        path = ROOT / name
        if wish == "write":
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
        elif not path.is_file() or path.read_text(encoding="utf-8") != text:
            old.append(name)
    print("\n".join(f"{name} is old: scripts/pages.py write" for name in old) or f"pages: {len(pages())}, as the programs say")
    return 1 if old else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
