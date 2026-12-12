"""Download the PlantDoc dataset in a way that works on Windows, macOS and Linux.

Some PlantDoc files have '?' in their name (copied from web URLs), which Windows
forbids, so a plain `git clone` fails on Windows. This script:
  1. clones the repository WITHOUT writing files to disk (git objects only),
  2. reads every file out of git with `git ls-tree` + `git cat-file`
     (these commands never check if names are valid on the OS),
  3. writes each file under a Windows-safe name (see safe_filename).

The same renaming is applied on every OS, so the dataset is identical everywhere.

Usage (from the project root):
    python -m tomato_agent.data.download_plantdoc
"""

import argparse
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

REPO_URL = "https://github.com/pratikkayal/PlantDoc-Object-Detection-Dataset.git"
_INVALID_CHARS = re.compile(r'[<>:"|?*]')  # characters Windows does not allow in file names


def safe_filename(name: str) -> str:
    """Replace characters forbidden on Windows by '_'.

    >>> safe_filename("1421_0.jpeg?itok=FMtmgePj.jpg")
    '1421_0.jpeg_itok=FMtmgePj.jpg'
    """
    return _INVALID_CHARS.sub("_", name)


def clone_git_objects(git_dir: Path) -> None:
    """Shallow, bare clone: downloads the data but writes no working files."""
    if git_dir.exists():
        print(f"Reusing existing git data in {git_dir}")
        return
    print(f"Cloning {REPO_URL} (~1 GB, a few minutes)...")
    subprocess.run(["git", "clone", "--depth", "1", "--bare", REPO_URL, str(git_dir)], check=True)


def remove_tree(path: Path) -> None:
    """shutil.rmtree that also deletes read-only files (Windows marks git files read-only)."""

    def make_writable_and_retry(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=make_writable_and_retry)
    else:
        shutil.rmtree(path, onerror=make_writable_and_retry)


def list_files_in_git(git_dir: Path) -> list[tuple[str, str]]:
    """Return (object_id, path) for every file in the latest commit.

    `git ls-tree` only READS the list of files, it never checks if names are valid
    on this OS, so it works on Windows even with '?' in the names.
    """
    out = subprocess.run(
        ["git", f"--git-dir={git_dir}", "ls-tree", "-r", "-z", "HEAD"],
        capture_output=True, check=True,
    ).stdout
    files = []
    for record in out.split(b"\0"):  # -z: records separated by NUL, names never quoted
        if not record:
            continue
        meta, path = record.split(b"\t", 1)
        _mode, obj_type, obj_id = meta.split()
        if obj_type == b"blob":  # blob = file content in git's vocabulary
            files.append((obj_id.decode(), path.decode("utf-8")))
    return files


def extract_with_safe_names(git_dir: Path, dest: Path) -> int:
    """Read every file's content from git and write it under a Windows-safe name."""
    if dest.exists():
        remove_tree(dest)
    dest.mkdir(parents=True)

    files = list_files_in_git(git_dir)
    # `git cat-file --batch`: we send object ids, git answers with "<id> blob <size>" + the bytes
    proc = subprocess.Popen(["git", f"--git-dir={git_dir}", "cat-file", "--batch"],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    n_renamed = 0
    for obj_id, path in files:
        proc.stdin.write(f"{obj_id}\n".encode())
        proc.stdin.flush()
        size = int(proc.stdout.readline().split()[2])
        content = proc.stdout.read(size)
        proc.stdout.read(1)  # trailing newline after each object

        safe = "/".join(safe_filename(part) for part in path.split("/"))
        n_renamed += safe != path
        target = dest / safe
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("git cat-file failed")
    print(f"Extracted {len(files)} files to {dest} ({n_renamed} renamed for Windows compatibility)")
    return len(files)


def main() -> None:
    parser = argparse.ArgumentParser(description="Download PlantDoc with Windows-safe file names.")
    parser.add_argument("--git-dir", type=Path, default=Path("data/raw/plantdoc.git"))
    parser.add_argument("--dest", type=Path, default=Path("data/raw/plantdoc"))
    args = parser.parse_args()

    clone_git_objects(args.git_dir)
    extract_with_safe_names(args.git_dir, args.dest)


if __name__ == "__main__":
    main()
