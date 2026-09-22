"""Pre-commit hook integration: `arbiter hook install`.

Writes `.git/hooks/pre-commit` that grades the working tree and fails the
commit below a score threshold. An existing hook is preserved as
`pre-commit.arbiter-backup` and chained from the generated script, never
silently overwritten.
"""

from __future__ import annotations

import os
import shutil
import stat
from pathlib import Path

_TEMPLATE = """#!/bin/sh
# Installed by `arbiter hook install` — grade before commit.
{backup_run}
python -m arbiter . --fail-under {threshold}
status=$?
if [ $status -ne 0 ]; then
    echo "arbiter: score below {threshold} — commit blocked" >&2
fi
exit $status
"""


class HookInstallError(Exception):
    pass


def install_hook(repo_path: str | Path, threshold: int = 70) -> Path:
    """Install the arbiter pre-commit hook. Returns the hook path."""
    root = Path(repo_path)
    git_dir = root / ".git"
    if not git_dir.is_dir():
        # worktree: .git is a file pointing at the real gitdir
        if git_dir.is_file():
            gitdir_line = git_dir.read_text().strip()
            real = gitdir_line.split("gitdir:", 1)[-1].strip()
            git_dir = Path(real)
            # hooks live in the common dir, not the worktree dir
            commondir = git_dir / "commondir"
            if commondir.is_file():
                git_dir = git_dir.parent / commondir.read_text().strip()
        else:
            raise HookInstallError(f"{root} is not a git repository")
    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook = hooks_dir / "pre-commit"

    backup_run = ""
    if hook.exists():
        backup = hooks_dir / "pre-commit.arbiter-backup"
        shutil.copy2(hook, backup)
        backup_run = f'sh "$(dirname "$0")/pre-commit.arbiter-backup" || exit $?\n'

    hook.write_text(_TEMPLATE.format(backup_run=backup_run, threshold=threshold), encoding="utf-8", newline="\n")
    if os.name != "nt":
        hook.chmod(hook.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return hook
