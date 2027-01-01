# Architecture (beonux-ai)

| Part | File | What it does |
| :--- | :--- | :--- |
| Command | `usr/bin/beonux-assist` | Answers a question, suggests commands, keeps the permissions, downloads the model |
| Service | `usr/lib/systemd/user/beonux-ai.service` | Runs `llama-server` with the model for one person, on the socket `$XDG_RUNTIME_DIR/beonux-ai/model.sock` |
| Plugin | `shell/PLUGINS/BeonuxAI` | Shows answers in the search panel of the Beonux shell |
| Door for agents | `usr/bin/beonux-agent`, `usr/lib/beonux-ai/beonux_agent` | Lets an agent that the person starts see the screen, and use it with a second yes, over the Model Context Protocol |
| Question about a tool | `usr/lib/tunnelward/ask` | The guard of tools starts it for each question. It has the desktop ask the person, and writes one word: `once`, `session` or `no`. Without a word the guard does not pass the call |
| Setup entry | `usr/share/applications/beonux-ai-setup.desktop` | Starts the download from the launcher |

## Data

| What | Where | Kept |
| :--- | :--- | :--- |
| Model (1.12 GB) | `~/.local/share/beonux/models/default.gguf` | until you delete it |
| Permissions | `~/.config/beonux/ai-policy.json` | until you delete it |

Beonux AI saves no question and no answer. The launcher, in which questions are typed, remembers the last 50 searches, and leaves the questions out.

## The door for agents

An agent starts `beonux-agent` and speaks with it over its input and output, one JSON message in each line. It understands the protocol of 2026-07-28 and the four versions before it.

| Part | What it does |
| :--- | :--- |
| `server.py` | Reads the messages, at most 64 KiB each, and answers one call after another; up to 8 wait |
| `tools.py` | The tools: `take_picture` and `list_windows` look; `click`, `scroll`, `type_text`, `press_keys` and `use_window` act; `use_terminal` asks for one terminal; `end_control` ends |
| `desktop.py` | Asks the window manager on the socket in `NIRI_SOCKET`, and keeps what the person answered |
| `picture.py` | Reads the picture of the window manager, deletes its file and packs it as a small PNG |

The window manager asks the person, shows Stop and takes the picture. The permission belongs to the connection, so it ends with the program. The first call of an agent waits up to 60 seconds for the person.

The question says whether the agent wants to look only, or to click and type too. When an agent that looks wants to act, `beonux-agent` ends the permission and asks anew. After the answer "Only Look" it refuses to act until it is started again, and looking goes on.

| Rule for acting | Who keeps it |
| :--- | :--- |
| A place is a pixel of the newest picture, and the same window is still there | The window manager |
| Terminals, System Settings, private windows and the shell are closed | The window manager |
| After a touch of the person, a new picture comes first | Both |
| A text goes in pieces of 20 letters with a pause of 50 ms between them, so that the app can answer. The first refusal ends it, and the agent hears how many arrived | `tools.py` |
| Nothing is done twice: a lost answer is told as "perhaps it was done" | `desktop.py` |

## How it starts

The service has a condition on the model file, so it does nothing without one. `beonux-assist setup` downloads the model, compares its SHA-256 and enables the service. Questions about using Beonux never reach the model: `beonux-assist` answers them from `usr/share/beonux/ai/help.json`, and reads the keys from the desktop’s own shortcut file.

## Where files go

`beonux-search` stays in beonux-core, because it works without the assistant. `beonux-assist` looks for it in its own folder and answers without related files when it is missing.

The beonux-core image installs this repository as the package `beonux-ai`. The plugin goes to `/usr/lib/beonux-shell/PLUGINS/BeonuxAI`, inside the folder of the shell.

## Known gaps

These are open in the [Beonux plan](https://github.com/beonux/beonux-core/blob/main/docs/IMPLEMENTATION-PLAN.md):

- Once the service is enabled it starts at every sign-in. The model leaves the memory five minutes after the last question, and the next one brings it back.

These are open for `beonux-agent`:

- It was tested against a pretend desktop, and tried on a running image with a test program. No real agent has used it there yet.
- Claude Code and Codex accept it with one command.
- It has no Lean proof. It is written in Python, and Anneal reads Rust.
