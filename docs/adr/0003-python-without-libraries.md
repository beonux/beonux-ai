<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# ADR 0003: Python, and only its own library

- **Status:** Accepted
- **Date:** 2026-12-31, written down after the fact
- **Decided by:** The author of the code. The owner confirms it with the signed release

## Context

Both programs mostly read, ask and write text. Every library would be code that nobody here has read, in a program that sees the screen.

## Decision

Python with its standard library. No package from PyPI, neither for the programs nor for their tests.

## What follows

- There is nothing to compile, and a person can read what runs.
- We wrote the part of the Model Context Protocol that we need ourselves, and tests hold it.
