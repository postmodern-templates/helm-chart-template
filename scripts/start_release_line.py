"""Start a maintenance line: push release/<major>.x at that major's newest release.

Run it with `mise run start-release-line <major>`. It branches from the newest
`v<major>.Y.Z` tag on the remote, so the line starts exactly where that major's last
release left off, and pushes the branch without touching your checkout.

See the Branching docs page's Maintenance Lines section.
"""

import os
import re
import shutil

# S404: drives real CLI tools below; no untrusted input, no shell=True.
import subprocess  # noqa: S404
import sys


def run(*args: str) -> str:
    """Run a command and return its stripped output, exiting with its error if it fails.

    Returns:
        The command's standard output.

    """
    # which() finds .cmd wrappers, such as az's on Windows, that subprocess can't.
    executable = shutil.which(args[0]) or args[0]
    result = subprocess.run(  # noqa: S603
        [executable, *args[1:]], capture_output=True, text=True, check=False
    )
    if result.returncode:
        sys.exit(f"{' '.join(args)} failed:\n{result.stderr.strip()}")
    return result.stdout.strip()


def newest_release(major: int) -> str:
    """Return the newest stable tag of `major` on the remote.

    Returns:
        The tag, such as v1.4.2.

    """
    run("git", "fetch", "--quiet", "--tags", "origin")
    tags = [
        tag
        for tag in run("git", "tag", "--list", f"v{major}.*").split()
        if re.fullmatch(r"v\d+\.\d+\.\d+", tag)
    ]
    if not tags:
        sys.exit(f"There's no v{major}.Y.Z release to start release/{major}.x from.")
    return max(tags, key=lambda tag: tuple(int(part) for part in tag[1:].split(".")))


def main() -> None:
    """Push release/<major>.x at the newest release of the major given."""
    value = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("usage_major", "")
    if not value.isdigit():
        sys.exit("Give the major version to maintain, such as 1.")
    major = int(value)
    branch = f"release/{major}.x"
    if run("git", "ls-remote", "--heads", "origin", f"refs/heads/{branch}"):
        sys.exit(f"{branch} already exists on the remote.")
    tag = newest_release(major)
    # Concatenated, not an f-string: Jinja would read the f-string's doubled braces.
    commit = run("git", "rev-parse", tag + "^{commit}")
    run("git", "push", "--quiet", "origin", f"{commit}:refs/heads/{branch}")
    print(f"Pushed {branch} at {tag}. Backport fixes to it with pull requests.")


if __name__ == "__main__":
    main()
