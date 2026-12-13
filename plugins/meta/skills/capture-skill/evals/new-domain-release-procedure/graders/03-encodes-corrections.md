---
type: llm
focus: trace
weight: 1
---

The SKILL.md (or its scripts) runs make test, generates the changelog with git cliff, tags with make tag VERSION=... rather than git tag, and removes dist/ before goreleaser release --clean.
