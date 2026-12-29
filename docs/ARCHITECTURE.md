# Architecture (beonux-ai)

| Part | File | What it does |
| :--- | :--- | :--- |
| Command | `usr/bin/beonux-assist` | Answers a question, suggests commands, keeps the permissions, downloads the model |
| Service | `usr/lib/systemd/user/beonux-ai.service` | Runs `llama-server` with the model for one person, on the socket `$XDG_RUNTIME_DIR/beonux-ai/model.sock` |
| Plugin | `shell/PLUGINS/BeonuxAI` | Shows answers in the search panel of the Beonux shell |
| Setup entry | `usr/share/applications/beonux-ai-setup.desktop` | Starts the download from the launcher |

## Data

| What | Where | Kept |
| :--- | :--- | :--- |
| Model (1.12 GB) | `~/.local/share/beonux/models/default.gguf` | until you delete it |
| Permissions | `~/.config/beonux/ai-policy.json` | until you delete it |

Questions and answers are not saved.

## How it starts

The service has a condition on the model file, so it does nothing without one. `beonux-assist setup` downloads the model, compares its SHA-256 and enables the service. Questions about using Beonux never reach the model: `beonux-assist` answers them from `usr/share/beonux/ai/help.json`, and reads the keys from the desktop’s own shortcut file.

## Where files go

`beonux-search` stays in beonux-core, because it works without the assistant. `beonux-assist` looks for it in its own folder and answers without related files when it is missing.

The beonux-core image installs this repository as the package `beonux-ai`. The plugin goes to `/usr/lib/beonux-shell/PLUGINS/BeonuxAI`, inside the folder of the shell.

## Known gaps

These are open in the [Beonux plan](https://github.com/beonux/beonux-core/blob/feat/v0.0.1/docs/IMPLEMENTATION-PLAN.md):

- Once the service is enabled it starts at every sign-in and keeps the model in memory.
