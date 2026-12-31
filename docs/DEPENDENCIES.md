<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# What beonux-ai takes from others, and why

`make check` compares the second and third table with the files of the repository: a new dependency without a reason fails, and so does a line about one that is gone. A new one also needs the owner's yes, by name.

## On the computer

| What | Needed for |
| :--- | :--- |
| Python 3.12 or newer | both programs. They use its own library only |
| systemd | starting the model for one person, and nothing else |
| llama.cpp | running the model. Without it only the sheet of facts answers |
| Qwen2.5 1.5B Instruct | the model, Apache-2.0. A person downloads it after a question; it is not in this repository |

## For tests

| Name | Version | Why |
| :--- | :--- | :--- |
| `gcr.io/oss-fuzz-base/base-builder-python` | by digest | Builds the fuzz target for ClusterFuzzLite |
| `google/clusterfuzzlite` | by commit | Runs the fuzz target on each pull request |
| `rust-code-analysis-cli` | 0.0.25 | Measures how hard a function is to read |
| `beonux-i18n` | by commit | Checks the French words. It is ours |
| `ubuntu` | 26.04, by digest | The development container |
| `archlinux` | by digest | A trial of the package, in CI only |

`ruff`, in `.github/ruff.txt` with its checksum, checks our Python in CI. `passmcp` 0.0.11, fetched from its release and compared with its checksum, checks `beonux-agent` as an agent would use it.

## For CI and releases

| Name | Version | Why |
| :--- | :--- | :--- |
| `actions/checkout` | by commit | Fetches the source |
| `actions/upload-artifact` | by commit | Keeps the files of a release with the run |
| `actions/download-artifact` | by commit | Hands them to the next job |
| `actions/attest-build-provenance` | by commit | Signs who built the files of a release |
| `github/codeql-action` | by commit | Looks for weaknesses, and takes the reports of the other scanners |
| `ossf/scorecard-action` | by commit | Measures how this repository is kept |
