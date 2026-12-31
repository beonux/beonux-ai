<!-- SPDX-License-Identifier: MIT OR Apache-2.0 -->

# ADR 0002: The model chooses among numbers

- **Status:** Accepted
- **Date:** 2026-12-31
- **Decided by:** The author of the code. The owner confirms it with the signed release

## Context

A small model invents names. In a search over the parts of Beonux an invented part would be a false statement about a licence or an owner.

## Decision

A plain search finds at most 40 parts. The model gets them as a numbered list and answers with numbers. Everything else in its answer is ignored.

## What follows

- The worst that a wrong answer, or a misleading description in the list, can do is a bad order.
- When the model is off or slow, the list stays as the plain search gave it.
