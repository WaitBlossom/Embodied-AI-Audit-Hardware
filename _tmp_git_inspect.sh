#!/bin/bash
set +u
cd ~/ProjectLab
echo "== untracked excluding .venv"
git status --short --untracked-files=all | grep '^??' | grep -v '\.venv/' | head -80
echo "== venv entry count"
git status --short --untracked-files=all | grep '^??' | grep -c '\.venv/'
echo "== size lab10_11 excl venv"
du -sh --exclude=.venv lab10_11
echo "== dirs in lab10_11"
ls -la lab10_11
echo "== secrets scan"
grep -rn --exclude-dir=.venv --exclude-dir=.git --exclude-dir=__pycache__ -E 'sk-[A-Za-z0-9]{10,}' lab10_11 realcar lab9 lab8 lab5 2>/dev/null | head -5
echo "== branch"
git fetch origin 2>&1 | tail -1
git status -sb | head -1
