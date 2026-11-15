#!/usr/bin/env python3
"""Writes the Node releasers' keys into entries/languages/node.json.

Stack accepts a Node release the catalogue lacks only when one of these keys
signed its SHASUMS256.txt. They come from a checkout of
https://github.com/nodejs/release-keys, whose keys.list names every key that
signed a release and whose keys/<fingerprint>.asc holds each one, so the list
here is exactly that repository's at the commit checked out. Review the diff
before committing it: it decides whose signature installs Node.

    git clone https://github.com/nodejs/release-keys /path/to/release-keys
    python3 node-release-keys.py /path/to/release-keys
    python3 build.py
"""

import json
import re
import sys
from pathlib import Path

ENTRY = Path("entries/languages/node.json")
FINGERPRINT = re.compile(r"[0-9A-F]{40}")
FORMAT = "openpgp-detached"


def signers(checkout):
    listed = (checkout / "keys.list").read_text().split()
    if not listed:
        raise ValueError(f"{checkout / 'keys.list'} names no key")
    found = []
    for fingerprint in listed:
        if not FINGERPRINT.fullmatch(fingerprint):
            raise ValueError(f"keys.list names {fingerprint!r}, which is not a fingerprint")
        key = (checkout / "keys" / f"{fingerprint}.asc").read_text().strip() + "\n"
        found.append({"fingerprint": fingerprint, "key": key})
    return found


def with_signatures(defaults, signatures):
    """defaults with signatures placed right after the resolver they serve."""
    placed = {}
    for name, value in defaults.items():
        if name == "signatures":
            continue
        placed[name] = value
        if name == "resolver":
            placed["signatures"] = signatures
    return placed


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2

    try:
        listed = signers(Path(sys.argv[1]))
    except (OSError, ValueError) as read_error:
        print(read_error, file=sys.stderr)
        return 1

    document = json.loads(ENTRY.read_text())
    signatures = {"format": FORMAT, "signers": listed}
    signed_since = document["defaults"].get("signatures", {}).get("signed_since")
    if signed_since:
        signatures["signed_since"] = signed_since
    document["defaults"] = with_signatures(document["defaults"], signatures)
    ENTRY.write_text(json.dumps(document, indent=2) + "\n")
    print(f"wrote {len(listed)} keys into {ENTRY}; run build.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
