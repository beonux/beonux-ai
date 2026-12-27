# Architecture (beonux-ai)

| Part | File | What it does |
| :--- | :--- | :--- |
| Command | `usr/bin/beonux-assist` | Answers a question, suggests commands, keeps the permissions, downloads the model |
| Service | `usr/lib/systemd/user/beonux-ai.service` | Runs `llama-server` with the model for one person, on `127.0.0.1:11434` |
| Plugin | `shell/PLUGINS/BeonuxAI` | Shows answers in the search panel of the Beonux shell |
| Setup entry | `usr/share/applications/beonux-ai-setup.desktop` | Starts the download from the launcher |
| Addresses | `etc/profile.d/95-beonux-ai-env.sh` | Points terminal tools at the local model |

## Data

| What | Where | Kept |
| :--- | :--- | :--- |
| Model (1.12 GB) | `~/.local/share/beonux/models/default.gguf` | until you delete it |
| Permissions | `~/.config/beonux/ai-policy.json` | until you delete it |

Questions and answers are not saved.

## How it starts

The service has a condition on the model file, so it does nothing without one. `beonux-assist setup` downloads the model, compares its SHA-256 and enables the service. Without the model, `beonux-assist` answers from a short built-in list.

## Where files go

`beonux-search` stays in beonux-settings, because it works without the assistant. `beonux-assist` looks for it in its own folder and answers without related files when it is missing.

The beonux-core image installs this repository as the package `beonux-ai`. The plugin goes to `/usr/lib/beonux-shell/PLUGINS/BeonuxAI`, inside the folder of the shell.

## Known gaps

These are open in the [Beonux plan](https://github.com/beonux/beonux-core/blob/feat/v0.0.1/docs/IMPLEMENTATION-PLAN.md), mostly under P0.21:

- A damaged permissions file is ignored, and the defaults apply. It should stop with a message.
- `offline_only` is a setting that nothing checks. An address in the permissions file is used as it is.
- Once the service is enabled it starts at every sign-in and keeps the model in memory.
- System Settings has no page for the assistant yet.
