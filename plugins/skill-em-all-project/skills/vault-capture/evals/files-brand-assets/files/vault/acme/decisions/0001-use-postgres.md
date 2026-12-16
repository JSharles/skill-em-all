---
type: adr
project: acme
status: active
created: 2026-10-05
updated: 2026-10-05
date: 2026-10-05
decision_makers:
  - Jean-Charles
based_on:
  - "[[acme/product/vision]]"
---

# Use PostgreSQL for bookings

## Context and Problem Statement

Bookings need a database. Which one?

## Considered Options

- PostgreSQL
- MySQL

## Decision Outcome

Chosen option: PostgreSQL, because it is the team's default and handles concurrent writes well.

### Consequences

- Good, because the team knows it.
- Bad, because each install needs a database server to run and back up.
