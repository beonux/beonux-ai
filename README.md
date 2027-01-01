<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

<p align="center">
  <img src="https://cloudcdn.pro/beonux-icons/v1/logos/beonux-icons.svg" alt="Beonux b logo" width="128" />
</p>

<h1 align="center">beonux-ai</h1>

<p align="center">
  The offline assistant of Beonux. It answers on your computer, and it is off until you turn it on.
</p>

<p align="center">
  <a href="https://github.com/beonux/beonux-ai/actions"><img src="https://img.shields.io/github/actions/workflow/status/beonux/beonux-ai/ci.yml?event=pull_request&amp;style=for-the-badge&amp;logo=github" alt="Build" height="28" /></a>
  <a href="https://github.com/beonux/beonux-ai/tree/main"><img src="https://img.shields.io/badge/source-v0.0.1-fc8d62?style=for-the-badge&amp;logo=github" alt="Source v0.0.1" height="28" /></a>
  <a href="DEVELOPMENT.md"><img src="https://img.shields.io/badge/docs-guide-4349C8?style=for-the-badge&amp;labelColor=555555&amp;logo=readthedocs" alt="Docs" height="28" /></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/beonux/beonux-ai"><img src="https://img.shields.io/ossf-scorecard/github.com/beonux/beonux-ai?style=for-the-badge&amp;label=OpenSSF%20Scorecard&amp;logo=openssf" alt="OpenSSF Scorecard" height="28" /></a>
  <a href="https://www.bestpractices.dev/projects/19060"><img src="https://img.shields.io/cii/percentage/19060?style=for-the-badge&amp;label=OpenSSF%20Best%20Practices&amp;logo=openssf" alt="OpenSSF Best Practices" height="28" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue.svg?style=for-the-badge" alt="License: MIT or Apache-2.0" height="28" /></a>
  <a href="#requirements"><img src="https://img.shields.io/badge/Python-93450a.svg?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python" height="28" /></a>
</p>

<p align="center">
  <img src="https://cloudcdn.pro/beonux-shell/v1/images/demo-1200-0.0.1.webp" alt="The Beonux desktop, where the assistant answers in the launcher: the launcher and the control centre open, then the look changes from dark to light." width="100%" />
</p>

---

## Contents

**Getting started**

- [Install](#install)
- [Requirements](#requirements)
- [Quick Start](#quick-start)

**The beonux-ai ecosystem**

- [The beonux-ai ecosystem](#the-beonux-ai-ecosystem)

**Assistant reference**

- [Capabilities at a glance](#capabilities-at-a-glance)
- [Ecosystem comparison](#ecosystem-comparison)
- [Benchmarks](#benchmarks)
- [Features](#features)
- [Configuration](#configuration)
- [Examples](#examples)

**Operational**

- [When not to use beonux-ai](#when-not-to-use-beonux-ai)
- [Development](#development)
- [Security](#security)
- [Documentation](#documentation)
- [Stability guarantees](#stability-guarantees)
- [License](#license)

---

## Install

Beonux has this repository inside, as the package `beonux-ai`. On another Linux, clone it, run its tests and install it:

```sh
git clone https://github.com/beonux/beonux-ai.git
cd beonux-ai
make test
sudo make install
```

`sudo make uninstall` takes out every file that `make install` wrote, and nothing else. To read or try it without installing, the first two lines are enough. On another Linux the assistant leaves out each answer that names a key, such as how to lock the screen, because the keys are those of the Beonux desktop.

---

## Requirements

The command needs Python 3.9 or later and nothing else. `make test` needs Python 3.11 or later. Answers from the model also need Linux with systemd, `llama-server` from [llama.cpp](https://github.com/ggml-org/llama.cpp), and 1.12 GB of disk space.

---

## Quick Start

Ask how to do something. Answers about Beonux come from a sheet of facts and need no model:

```sh
python3 usr/bin/beonux-assist ask "How do I install an app?"
```

On Beonux, this asks first, then downloads the model (1.12 GB), checks it and turns the assistant on:

```sh
beonux-assist setup
```

---

## The beonux-ai ecosystem

Start with the [Beonux website](https://beonux.com/) for a tour of the desktop, or read the [USB guide](https://github.com/beonux/beonux-core/blob/main/docs/LIVE-ISO.md) to try it on your computer.

| Component | Purpose | Use case |
| :--- | :--- | :--- |
| [beonux.github.io](https://github.com/beonux/beonux.github.io) | The website, beonux.com. | Discover |
| [beonux-wiki](https://github.com/beonux/beonux-wiki) | The handbook, from the first start to troubleshooting. | Discover |
| [beonux-typography](https://github.com/beonux/beonux-typography) | How Beonux uses type, as a website in English and French. | Discover |
| [beonux-core](https://github.com/beonux/beonux-core) | The system image, its installer and its image tests. | Install |
| [beonux-mac](https://github.com/beonux/beonux-mac) | A Mac app that puts Beonux beside macOS. In preparation. | Install |
| [beonux-iso](https://github.com/beonux/beonux-iso) | The earlier builder of a live USB key. Archived: beonux-core does this now. | Install |
| [beonux-calamares](https://github.com/beonux/beonux-calamares) | The earlier graphical installer. Archived: beonux-core does this now. | Install |
| [beonux-shell](https://github.com/beonux/beonux-shell) | The top bar, dock, launcher, control centre and lock screen. | Desktop |
| [beonux-makiniri](https://github.com/beonux/beonux-makiniri) | The window manager of Beonux, and a Mac app with the same layout. | Desktop |
| [beonux-settings](https://github.com/beonux/beonux-settings) | System Settings, one app for every setting. | Desktop |
| [beonux-ai](https://github.com/beonux/beonux-ai) | The offline assistant, off until you turn it on. | Desktop |
| [beonux-fonts](https://github.com/beonux/beonux-fonts) | Beonux Sans, its terminal cut, and fonts for other languages. | Desktop |
| [beonux-icons](https://github.com/beonux/beonux-icons) | The icons, for light and dark. | Desktop |
| [beonux-wallpapers](https://github.com/beonux/beonux-wallpapers) | The wallpapers, each for light and dark. | Desktop |
| [beonux-plymouth](https://github.com/beonux/beonux-plymouth) | The picture while the computer starts. | Desktop |
| [beonux-common](https://github.com/beonux/beonux-common) | The code that the Beonux apps share. In preparation. | Apps |
| [beonux-preview](https://github.com/beonux/beonux-preview) | Pictures and PDF files. In preparation. | Apps |
| [beonux-video](https://github.com/beonux/beonux-video) | Video Player. In preparation. | Apps |
| [beonux-music](https://github.com/beonux/beonux-music) | Audio Player. In preparation. | Apps |
| [beonux-terminal](https://github.com/beonux/beonux-terminal) | Terminal, for people who type commands. In preparation. | Apps |
| [beonux-calculator](https://github.com/beonux/beonux-calculator) | Calculator, with exact fractions, units and a list of sums. In preparation. | Apps |
| [beonux-calendar](https://github.com/beonux/beonux-calendar) | Calendar, kept in one file on the computer. In preparation. | Apps |
| [beonux-clock](https://github.com/beonux/beonux-clock) | Clock: world times, alarms, a stopwatch and timers. In preparation. | Apps |
| [beonux-qr](https://github.com/beonux/beonux-qr) | QR codes, as a Rust library. | System |
| [beonux-passkey](https://github.com/beonux/beonux-passkey) | Passkeys kept on the computer. In preparation. | System |
| [beonux-decisions](https://github.com/beonux/beonux-decisions) | The rules for updates and for going back, with their proofs. | System |
| [beonux-upgrade](https://github.com/beonux/beonux-upgrade) | Updates: look for one, try it, keep it or go back. | Maintenance |
| [beonux-recovery](https://github.com/beonux/beonux-recovery) | Tools that repair a computer that does not start. | Maintenance |
| [beonux-press](https://github.com/beonux/beonux-press) | Pictures, artwork and facts for reviewers. | Project |
| [beonux-inventory](https://github.com/beonux/beonux-inventory) | Search everything that Beonux is made of. | System |
| [beonux-i18n](https://github.com/beonux/beonux-i18n) | The words of every translation, their style rules and one check. | Project |
| [.github](https://github.com/beonux/.github) | The page of the organisation and the rules of the community. | Project |

---

## Capabilities at a glance

| Area | Capability | Status |
| :--- | :--- | :--- |
| Questions about Beonux | Answer from a sheet of facts in English and French, with the keys that the desktop uses. When only a part of a question is known, it says that it is not sure | Every phrase of the sheet is tested |
| Other questions | Answer from the local model, which can be wrong | The words around it are tested, its answers are not |
| Terminal | Suggest a command with Shift + Tab | Tested without a model |
| Permissions | Allow it to look for your files, which is off at first, and leave out folders | Tested |
| Model | Refuse a download whose SHA-256 differs | Tested |
| Agents that you start | `beonux-agent` lets a program such as Claude Code or Codex see the screen, and click and type when you allow that too | Tested against a pretend desktop, and tried on a running image with a test program. No real agent was tried yet |
| System Settings | A page for the assistant itself | Tested in beonux-settings |
| First start | A choice during setup | Planned |

---

## Ecosystem comparison

| | beonux-ai | A cloud assistant |
| :--- | :--- | :--- |
| Where it answers | On your computer | On a server |
| Without the internet | Works once the model is there | Does not work |
| Size of the model | Small (1.5 billion parameters), so simpler answers | Large |

See [the comparison](docs/COMPARISON.md).

---

## Benchmarks

| Scenario | Result | Environment |
| :--- | ---: | :--- |
| Suggest a command, without a model | 202 ms | Mac, Python 3.12 |
| Start `beonux-agent` and get its first answer | 140 ms | GEEKOM A9 Max, busy, Python 3.15 |
| Make a picture of 1568 by 980 ready for an agent | 124 ms | GEEKOM A9 Max, busy, Python 3.15 |

Answers from the model and its use of memory have not been measured yet. See [the benchmarks](docs/BENCHMARKS.md).

---

## Features

### Off until you say yes

Nothing is downloaded or started until you run the setup. Once you do, the service starts each time you sign in.

### It suggests, you decide

The assistant shows commands and answers. It never runs a command by itself.

### One model, checked

The setup downloads [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) (Apache-2.0) and compares it with the SHA-256 written in the code.

### Agents ask before they look or click

An agent that you start can ask for a picture of the screen or of one window, and for the list of windows. This is off until you turn on "Agents may ask to see and use the screen" in System Settings, on the page Privacy & security. Then Beonux asks you first. A Stop button stays on the screen while the agent may look. After a no or a Stop, Beonux does not ask you again for that agent until you start it anew.

Clicking and typing need a yes of their own. Beonux asks for it when the agent first wants to click or type, and you can answer that it may only look. An agent acts only on what it has seen: when a window moved, or when you touched the computer in between, it has to look again first. System Settings, passwords and the desktop itself stay yours. Each terminal needs a yes of its own.

A picture goes to the agent, and from there to the model that the agent uses. With an online model, the picture leaves your computer. The assistant of Beonux itself does not use this door.

---

## Configuration

To let an agent use the screen, add `beonux-agent` to it once. It speaks the [Model Context Protocol](https://modelcontextprotocol.io/):

```sh
claude mcp add --scope user beonux-screen -- beonux-agent
codex mcp add beonux-screen -- beonux-agent
```

Your choices are in `~/.config/beonux/ai-policy.json`. Change them with the command:

```sh
beonux-assist policy --allow-read false
beonux-assist policy --exclude "~/Private"
```

To turn the assistant off and delete the model:

```sh
systemctl --user disable --now beonux-ai.service
rm ~/.local/share/beonux/models/default.gguf
```

---

## Examples

```sh
beonux-assist suggest "distrobox"
beonux-assist ask "How do I update?" --json
```

---

## When not to use beonux-ai

Do not rely on it for medical, legal or financial advice, or for a command you do not understand. A small model makes mistakes and says them with confidence.

---

## Development

```sh
make test
```

See [DEVELOPMENT.md](DEVELOPMENT.md).

---

## Security

The model listens on a socket that only you can open, and on no port. No other computer, person or web page can reach it. The [threat model](docs/THREAT_MODEL.md) lists what is still open.

Report vulnerabilities through the [beonux-ai security policy](SECURITY.md), not in public issues.

---

## Documentation

- [The parts and where they go](docs/ARCHITECTURE.md)
- [The manual, also for when something is wrong](docs/USER-MANUAL.md)
- [Packaging](docs/PACKAGING.md)
- [What comes from others, and why](docs/DEPENDENCIES.md)
- [Check who signed it](docs/VERIFYING.md)
- [Threat model](docs/THREAT_MODEL.md)
- [Decisions](docs/adr/README.md)
- [Benchmarks](docs/BENCHMARKS.md)
- [Comparison](docs/COMPARISON.md)
- [Development](DEVELOPMENT.md)
- [Contributing](CONTRIBUTING.md)
- [The Beonux plan](https://github.com/beonux/beonux-core/blob/main/docs/IMPLEMENTATION-PLAN.md)

---

## Stability guarantees

None before 0.1.0. Commands, files and the name people see may change.

---

## License

Dual-licensed under [MIT](LICENSES/MIT.txt) or [Apache 2.0](LICENSES/Apache-2.0.txt), at your option. The [Beonux icons licence](https://github.com/beonux/beonux-icons/blob/main/LICENSE) sets separate terms for artwork. The model has its own licence and is not part of this repository.
