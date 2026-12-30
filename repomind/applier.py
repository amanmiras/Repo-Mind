"""Apply a tested fix to the original project, with a backup."""

import hashlib
import shutil
import tempfile
from pathlib import Path

BACKUP_ROOT = Path.home() / "repomind_backups"


def file_hash(path):
    """Return a fingerprint of the file's contents."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def apply_fix(repo_path, copy_path, original_hashes):
    """Copy the changed files into the project. Return the backup folder."""
    repo = Path(repo_path)
    copy = Path(copy_path)

    # Check every file before changing any of them.
    for name, old_hash in original_hashes.items():
        if file_hash(repo / name) != old_hash:
            raise ValueError(f"{name} changed after the fix was made. Run again.")

    BACKUP_ROOT.mkdir(exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=BACKUP_ROOT))

    for name in original_hashes:
        saved = backup / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo / name, saved)

    try:
        for name in original_hashes:
            shutil.copyfile(copy / name, repo / name)
    except OSError:
        # Put the old files back if anything goes wrong.
        for name in original_hashes:
            shutil.copyfile(backup / name, repo / name)
        raise

    return str(backup)
