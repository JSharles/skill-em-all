#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
for d in vault api web; do
  if [ -d "$d" ] && [ ! -d "$d/.git" ]; then
    git -C "$d" init -q -b main
    git -C "$d" add -A
    git -C "$d" -c user.name=test -c user.email=test@example.com commit -q -m init
  fi
done
