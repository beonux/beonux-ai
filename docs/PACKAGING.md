<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# Packaging beonux-ai

For people who make a package for a distribution. Nothing is released yet; the addresses in the recipe are those that a release will have. [`pkg/arch`](../pkg/arch/PKGBUILD) has a recipe for Arch Linux. Each release trial builds it in a clean Arch Linux, installs it, asks the program for its version and takes it away again.

There is no recipe for Debian, Fedora, Homebrew or Nix, on purpose. The assistant answers from a sheet about Beonux, shows itself in the launcher of Beonux, and its agent asks for permission through the windows of Beonux. Elsewhere it would name keys that do nothing and wait for questions that never appear.

## What you take

| File | What it is |
| :--- | :--- |
| `beonux-ai-VERSION.tar.gz` | The source, as Git has it at the tag. There is nothing to compile |
| `beonux-ai-VERSION.spdx.json` | Every file with its checksum |
| `beonux-ai-VERSION.cdx.json` | The same list in the form CycloneDX, for programs that read only that one |
| `PKGBUILD` | The recipe, with the checksum of this release |
| `SHA256SUMS` | The checksums of all of them |

[VERIFYING.md](VERIFYING.md) shows how to check who signed and built them.

## Where the files go

```sh
make install DESTDIR=/the/folder/of/your/package
make uninstall DESTDIR=/the/folder/of/your/package
```

`uninstall` takes out the files that `install` wrote, each by its name. It deletes no folder, and leaves what somebody else put there.

| File | Why there |
| :--- | :--- |
| `/usr/bin/beonux-assist`, `/usr/bin/beonux-agent` | The two programs |
| `/usr/lib/tunnelward/ask` | Asks the person before an agent uses a tool. Only `tunnelward-guard` starts it |
| `/usr/lib/beonux-ai/` | The modules of the agent |
| `/usr/share/beonux/ai/help.json` | The sheet of facts |
| `/usr/share/applications/`, `/usr/share/man/man1/`, `/usr/share/licenses/beonux-ai/` | The entry for the set-up, the manual pages, the licences |
| `/usr/share/bash-completion/`, `/usr/share/fish/`, `/usr/share/zsh/` | What each shell offers on Tab |
| `/usr/lib/systemd/user/beonux-ai.service` | Runs the model for one person |
| `/usr/lib/beonux-shell/PLUGINS/BeonuxAI/` | The page in the settings and the answers in the launcher |

All but the last two follow `PREFIX`: systemd and the shell look for those only there. `make verify-install` compares an installation with this list under two prefixes and starts both programs from it.

A package never brings the model. It is downloaded by the person, after a question, and its checksum is compared.

## Licence

`MIT OR Apache-2.0`, both in `LICENSES/`.
