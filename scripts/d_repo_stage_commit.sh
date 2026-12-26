#!/bin/bash
set -u
cd /mnt/d/ClaudeCode/projects/ProLab
git add -A
echo "staged files: $(git diff --cached --name-only | wc -l)"
git diff --cached --stat | tail -3
echo '==== secret scan'
git diff --cached | grep -aiE 'sk-[a-zA-Z0-9]{16,}|api_key="?[a-zA-Z0-9]{16,}' | head -5
echo scan_done
echo '==== suspicious names'
git diff --cached --name-only | grep -iE 'sdkconfig|set_env|\.env$|\.key$|\.bin$' | head
