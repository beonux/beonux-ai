# Beonux AI Agent Instructions

This repository holds the offline assistant of Beonux: the command, the service that runs the model, and the search panel's plugin.

Until the owner says that 0.0.1 is ready and merges its pull request to `origin/main`, keep all release work on `feat/v0.0.1`. It has no date. Do not increment the release version or merge that pull request before then.

- **Versioning:** Starts at `0.0.1` and increments by `0.0.1`.
- **Branching:** Work on `feat/v<next-version>`; `main` stays empty until PR merge.
- **Verification:** Always run `make test` and `make coverage` after changes.
- **Off until yes:** Nothing is downloaded, copied or started before the person agrees. Never enable `beonux-ai.service` from a preset, a package script or the image (D54 in beonux-core).
- **Offline:** The model answers on this computer only. The service listens on `127.0.0.1` and never on another address.
- **The person decides:** The assistant suggests. It never runs a command or changes a setting by itself.
- **Agents:** `beonux-agent` is a door for agents that the person starts, not a part of the assistant. The desktop asks the person and shows Stop; this repository never decides that by itself. After a no or a Stop it does not ask again. A yes to looking is never used for clicking, and a click is never repeated by itself.
- **Dependencies:** none beyond Python's standard library and `llama.cpp`, which the image already has.
- **Name:** The name people see is not final. Do not add it to new places.
