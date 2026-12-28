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
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-blue.svg?style=for-the-badge" alt="License: MIT or Apache-2.0" height="28" /></a>
  <a href="#requirements"><img src="https://img.shields.io/badge/Python-93450a.svg?style=for-the-badge&amp;logo=python&amp;logoColor=white" alt="Python" height="28" /></a>
</p>

<p align="center">
  <img src="https://cloudcdn.pro/beonux-shell/v1/images/demo-1200-0.0.1.webp" alt="The Beonux shell on niri. Open the launcher and control centre, then switch from Dusk to Porcelain." width="100%" />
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

The Beonux image will carry this repository as the package `beonux-ai`. To read or test the files, clone it:

```sh
git clone --branch feat/v0.0.1 https://github.com/beonux/beonux-ai.git
cd beonux-ai
```

---

## Requirements

The command needs Python 3.9 or later and nothing else. Answers from the model also need Linux with systemd, `llama-server` from [llama.cpp](https://github.com/ggml-org/llama.cpp), and 1.12 GB of disk space.

---

## Quick Start

Ask something the built-in list knows. This needs no model:

```sh
python3 usr/bin/beonux-assist ask "verity"
```

On Beonux, this asks first, then downloads the model (1.12 GB), checks it and turns the assistant on:

```sh
beonux-assist setup
```

---

## The beonux-ai ecosystem

Start with the [Beonux website](https://beonux.com/) for a desktop tour, or read the [USB guide](https://github.com/beonux/beonux-core/blob/main/docs/LIVE-ISO.md) to try it on your hardware.

| Area | Repository | What you’ll find |
| --- | --- | --- |
| Discover | [beonux.github.io](https://github.com/beonux/beonux.github.io) | Explore the website and see how the desktop works. |
| Discover | [beonux-wiki](https://github.com/beonux/beonux-wiki) | Read the handbook, from the first boot to troubleshooting. |
| Install | [beonux-iso](https://github.com/beonux/beonux-iso) | Look up the earlier builder of a live USB key. The image of beonux-core replaces it. |
| Install | [beonux-core](https://github.com/beonux/beonux-core) | Inspect the CachyOS image, CPU profiles and verified system files. |
| Install | [beonux-calamares](https://github.com/beonux/beonux-calamares) | Look up the earlier graphical installer. The image of beonux-core brings its own. |
| Desktop | [beonux-plymouth](https://github.com/beonux/beonux-plymouth) | See the Beonux boot splash. |
| Desktop | [beonux-shell](https://github.com/beonux/beonux-shell) | Explore the panel, launcher and controls for the niri desktop. |
| Desktop | [beonux-makiniri](https://github.com/beonux/beonux-makiniri) | Follow the scrolling window manager: a Mac app today, and the start of our own for Beonux. |
| Desktop | [beonux-icons](https://github.com/beonux/beonux-icons) | Browse the icons for the Dusk and Porcelain themes. |
| Desktop | [beonux-fonts](https://github.com/beonux/beonux-fonts) | Get Beonux Sans, its terminal cut and the language fonts. |
| Desktop | [beonux-settings](https://github.com/beonux/beonux-settings) | Find the default shortcuts, terminal settings and session configuration. |
| Desktop | [beonux-ai](https://github.com/beonux/beonux-ai) | Meet the offline assistant, which is off until you turn it on. |
| System | [beonux-decisions](https://github.com/beonux/beonux-decisions) | Read the yes-or-no rules for updates and rollback, and their proofs. |
| Maintenance | [beonux-upgrade](https://github.com/beonux/beonux-upgrade) | Check for an update, try it once and choose which system to keep. |
| Maintenance | [beonux-recovery](https://github.com/beonux/beonux-recovery) | Inspect the EFI recovery tools for boot slots and Btrfs snapshots. |
| Project | [beonux-press](https://github.com/beonux/beonux-press) | Find screenshots, artwork and notes for reviewers. |
| Project | [.github](https://github.com/beonux/.github) | Visit the organization profile and find the community guidelines. |

---

## Capabilities at a glance

| Area | Capability | Status |
| :--- | :--- | :--- |
| Questions | Answer from the local model, or from a short built-in list without it | The list is tested |
| Terminal | Suggest a command with Shift + Tab | Tested without a model |
| Permissions | Turn off reading files or suggestions, and leave out folders | Tested |
| Model | Refuse a download whose SHA-256 differs | Tested |
| System Settings | A page of its own, and a choice during setup | Planned |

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

Answers from the model and its use of memory have not been measured yet. See [the benchmarks](docs/BENCHMARKS.md).

---

## Features

### Off until you say yes

Nothing is downloaded or started until you run the setup. Once you do, the service starts each time you sign in.

### It suggests, you decide

The assistant shows commands and answers. It never runs a command by itself.

### One model, checked

The setup downloads [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) (Apache-2.0) and compares it with the SHA-256 written in the code.

---

## Configuration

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
- [When something is wrong](docs/RUNBOOK.md)
- [Threat model](docs/THREAT_MODEL.md)
- [Benchmarks](docs/BENCHMARKS.md)
- [Comparison](docs/COMPARISON.md)
- [Development](DEVELOPMENT.md)
- [Contributing](CONTRIBUTING.md)
- [The Beonux plan](https://github.com/beonux/beonux-core/blob/feat/v0.0.1/docs/IMPLEMENTATION-PLAN.md)

---

## Stability guarantees

None before 0.1.0. Commands, files and the name people see may change.

---

## License

Dual-licensed under [MIT](LICENSES/MIT.txt) or [Apache 2.0](LICENSES/Apache-2.0.txt), at your option. The [Beonux icons licence](https://github.com/beonux/beonux-icons/blob/main/LICENSE) sets separate terms for artwork. The model has its own licence and is not part of this repository.
