---
tags: [skill-creator]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

On bosse sur acme (le code est dans ./code, mon clone du vault dans ./vault, DOCS_REPO=me/techne-vault). On vient de décider de passer de Postgres à SQLite pour la v1 : chaque espace tourne sur un seul petit serveur, il n'y a quasiment pas d'écritures concurrentes, et un seul fichier simplifie énormément les backups. On avait aussi regardé garder Postgres, ou prendre DuckDB, mais DuckDB est fait pour l'analytique. Ajoute cette décision au vault.

Input files: code/, vault/
