<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# ADR 0001: The model runs on the computer, without a port

- **Status:** Accepted
- **Date:** 2026-12-31, written down after the fact
- **Decided by:** The author of the code. The owner confirms it with the signed release

## Context

People ask an assistant things that they would tell nobody. A server would see them, and an open port could be asked by any program or web page.

## Decision

The model runs as a service of the person, behind a socket that only they can open. The service may use no other kind of connection.

## What follows

- Answers are simpler than those of a large online model, and the README says so.
- Without the download the assistant still answers what the sheet of facts knows.
- After five minutes without a question the model leaves the memory.
