# Development (beonux-ai)

| Command | What it does | Needs |
| :--- | :--- | :--- |
| `make check` | README, shell syntax, Python syntax and the service's address | Python 3, Bash |
| `make test` | The checks, the tests and a staged install | Python 3, Bash |
| `make coverage` | Fails when a line of a Python program never runs in a test | Python 3.12 |
| `make bench` | Times the command without a model | Python 3 |
| `make sbom` | Builds the list of files twice and compares | Python 3 |
| `make telemetry` | Prints the state of the repository as JSON | Python 3 |
| `make install DESTDIR=...` | Copies the files to a folder of your choice | nothing else |

The tests never start a real service and never download a model. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the parts, and `AGENTS.md` for repository rules.
