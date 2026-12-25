"""Offline catalog backup. Never sends commands to an OLT."""
import argparse
import json
import os
from pathlib import Path

def backup(source, destination):
    raw = Path(source).read_bytes()
    if not isinstance(json.loads(raw), list):
        raise ValueError("Invalid device catalog")
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        Path(destination).unlink(missing_ok=True)
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("destination")
    args = parser.parse_args()
    backup(args.source, args.destination)
