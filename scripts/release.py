"""Validate the latest stable upstream release and update a package's version file."""

import json
from pathlib import Path
import re
import sys

PROJECTS = {
    "aria": r"([0-9]+\.[0-9]+\.[0-9]+)",
    "derper": r"(v[0-9]+\.[0-9]+\.[0-9]+)",
    "frp": r"v([0-9]+\.[0-9]+\.[0-9]+)",
    "qbittorrent-enhanced": r"release-([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)",
    "volto": r"v([0-9]+\.[0-9]+\.[0-9]+)",
}


def update_version(project, release, directory):
    """Validate release metadata for project and update directory/version when changed."""
    pattern = PROJECTS[project]
    tag = release["tag_name"]
    match = re.fullmatch(pattern, tag) if isinstance(tag, str) else None
    if release["draft"] is not False or release["prerelease"] is not False or not match:
        raise ValueError(f"Unexpected release tag for {project}: {tag!r}")
    version = match.group(1)
    version_file = directory / "version"
    changed = version_file.read_text().strip() != version
    if changed:
        version_file.write_text(version + "\n")
    return tag, changed


if __name__ == "__main__":
    project = sys.argv[1]
    tag, changed = update_version(project, json.load(sys.stdin), Path("packages") / project)
    print(f"tag={tag}")
    print(f"changed={str(changed).lower()}")
