# Changelog

All notable changes to this project will be documented in this file.

## [0.0.1] - Unreleased

### Highlights

* **Answers without the internet**: Beonux AI answers on your computer, and nothing you ask leaves it.
* **Off until you say yes**: nothing is downloaded or read before you allow it, and it never changes a setting.
* **Agents ask first**: an agent sees your screen only after you have said yes, and a Stop button stays in sight.

### Changes

- When the download is finished, the launcher opens by itself, ready for your question. Before, you had to know where to ask.
- The assistant says how to stop an agent: Super + Alt + Escape, or the Stop button.
- The answers no longer promise that a person can take an update back. If a new version does not start, the computer starts the one before.
- The README says how to install the assistant on another Linux and how to take it out again. CI checks the licence of every file.
- The answer on what Beonux sends names the same servers as the privacy text, and says that the weather is off until you turn it on.
- The desktop asks before an agent uses one of the tools that you gave it. `/usr/lib/tunnelward/ask` passes the question of the guard on, and shows each part of what the tool is given, so that a long one cannot hide another.
- `beonux-agent` names every version of the protocol that it speaks. It named only the newest one, although older agents could use it.
- A check on GitHub uses `beonux-agent` as an agent would, with passmcp. It fails when anything but the missing desktop is wrong.
- `make uninstall` takes out each file that `make install` wrote, by its name. The model, your choices and files of
  others stay.
- A release lists its files as CycloneDX too, beside SPDX.
- The permission to change settings is gone. It was offered, saved and never asked for: the assistant cannot change one. The page of the launcher no longer shows for a moment that files may be read when they may not.
- `beonux-assist parts` puts the parts of Beonux that answer a question first, for the search over everything that Beonux is made of. The model chooses among numbers, so it cannot name a part that is not there.
- Both programs have a manual page, and bash, fish and zsh offer their commands and options on Tab. All of it is written from the programs. Both know `--version`.
- `make install` takes a `PREFIX`. There is a recipe for Arch Linux, which is built, installed, asked and removed in a clean Arch Linux.
- A release is rehearsed: source, list of files, checksums and text. A signed tag makes a draft, and the owner publishes it.
- A container for developers, the reason for each thing that comes from others, and how to check who signed.
- A report about security gets an answer within 14 days.
- An agent asks for each terminal with `use_terminal`. Before the yes it sees nothing of it: neither a picture nor its title.
- Beonux AI opens apps. Write `? open Files` in the launcher, or `? ouvre Fichiers`, and press Enter. It offers only apps that are installed, and nothing opens by itself.
- A question that an agent takes back at once leaves the screen. It stayed there when the desktop had not yet said that it shows it.
- Add `beonux-agent`. An agent that you start can see the screen or one window after Beonux has asked you. We have tried this with a test program of our own, and not yet with Claude Code or Codex. It can click, scroll, type and press keys when you allow that too.
- A check on GitHub holds the French texts to the words and the style of [beonux-i18n](https://github.com/beonux/beonux-i18n).
- The launcher shows an answer in full as soon as it is there, and never under another question. Before, it left out every answer that did not hold the words of the question.
- A question of one word that exists in both languages is answered in that of the computer.
- The assistant knows more of what people ask: who can read what they type, advertising, brightness, sound, downloads, the calendar, agents, notes, music, films, pictures, a USB stick, the weather. For an alarm or a timer it names Clock.
- Find a fact also when a person uses another word for the same thing, such as program for app or quit for close.
- Do not show an answer that names a menu or a button which Beonux does not have.
- Go on with a download after the connection was lost, up to four more times, and say so when the address could not be found.
- Questions about using Beonux, and about a person's data, are answered from a sheet of facts in English and French, with the keys of the desktop.
- Say how far the download is, and that Beonux AI is ready. The set-up speaks French.
- Show answers without the signs of Markdown.
- The window of the set-up stays until its last words are read. A terminal shows whole words at its edge.
- Add tests that cover the whole command, a fuzz target for the permissions file, a benchmark and the package recipe.
- Take the size of the heading and the space between settings from the theme.
- Ask before the 1.12 GB download. Opening Set Up Beonux AI started it at once. `beonux-assist setup --yes` asks nothing.
- Leave Read your files off until a person turns it on, and when the permissions file cannot be read. Only what a person chose is saved.
- Follow standards v0.0.27. Diagrams say what they show, in light and dark, and a check keeps them so.
- Measure every Python script, also the ones that a test starts, and cover each of their lines with a test. The old check counted three scripts.
