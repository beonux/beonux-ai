# Development (beonux-ai)

| Command | What it does | Needs |
| :--- | :--- | :--- |
| `make check` | README, shell syntax, Python syntax and the service's address | Python 3, Bash |
| `make test` | The checks, the tests and a staged install | Python 3, Bash |
| `make coverage` | Fails when a line of a Python program never runs in a test | Python 3.12 |
| `make bench` | Times the command without a model | Python 3 |
| `make sbom` | Builds the list of files twice and compares | Python 3 |
| `make pages` | Writes the manual pages and the words for Tab from the programs | Python 3 |
| `make licences` | Every file names its licence | reuse |
| `make complexity` | Fails when a function is harder to read than the limits allow | rust-code-analysis-cli 0.0.25 |
| `ruff check .` | Lints the Python | ruff, the version in `.github/ruff.txt` |
| `shellcheck scripts/bench.sh .clusterfuzzlite/build.sh` | Lints the shell scripts | shellcheck |
| `beonux-i18n check shell/PLUGINS/BeonuxAI/translations/fr.json` | Fails when a French text is missing or wrong | beonux-i18n |
| `python3 -I scripts/check_agent_server.py PASSMCP` | Compares `beonux-agent` with the protocol for tools | passmcp 0.0.11 |
| `make install DESTDIR=...` | Copies the files to a folder of your choice | nothing else |

A container with everything is in `.devcontainer`: `docker build --tag work .devcontainer`. CI builds it from nothing and runs `make test` in it.

The tests never start a real service and never download a model. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the parts, and `AGENTS.md` for repository rules.
