"""Encrypted offline recovery of application data (not OLT hardware config).

Stop the service before export. Restore always creates a NEW directory.
No file from the archive controls the destination path.
"""
import argparse
import base64
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken

FILES = ("devices.json", "ftth.sqlite3")

def key():
    return Fernet(os.environ["OLT_BACKUP_KEY"].encode())

def check_data(name, raw):
    if name == "devices.json":
        data = json.loads(raw)
        if not isinstance(data,list) or not all(isinstance(d,dict) and isinstance(d.get("id"),str) for d in data):
            raise ValueError("Invalid device catalog")
        if len({d["id"] for d in data}) != len(data):
            raise ValueError("Duplicate device IDs")
    elif name == "ftth.sqlite3":
        # Integrity-check an isolated temporary database, never the active file.
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/name
            p.write_bytes(raw)
            with sqlite3.connect(f"file:{p}?mode=ro", uri=True) as db:
                if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise ValueError("Invalid FTTH database")
                db.execute("SELECT id, device, created, action, data FROM revisions LIMIT 1")

def make_backup(source, target, cipher):
    source, target = Path(source), Path(target)
    if not source.is_dir():
        raise ValueError("State directory does not exist")
    if any((source / ("ftth.sqlite3"+s)).exists() for s in ("-wal","-shm","-journal")):
        raise ValueError("SQLite sidecars exist; stop service and checkpoint database before backup")
    data = {}
    for name in FILES:
        path = source/name
        if path.exists():
            raw = path.read_bytes()
            check_data(name,raw)
            data[name] = {"sha256":hashlib.sha256(raw).hexdigest(),"base64":base64.b64encode(raw).decode()}
    if not data:
        raise ValueError("No application state found")
    token = cipher.encrypt(json.dumps({"schema":1,"files":data}).encode())
    fd = os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(token);stream.flush();os.fsync(stream.fileno())
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return list(data)

def read_backup(source, cipher):
    try:
        payload = json.loads(cipher.decrypt(Path(source).read_bytes()))
    except (InvalidToken, ValueError):
        raise ValueError("Invalid backup or key") from None
    if not isinstance(payload,dict) or payload.get("schema") != 1 or not isinstance(payload.get("files"),dict):
        raise ValueError("Unsupported backup")
    result = {}
    for name, item in payload["files"].items():
        if name not in FILES:
            raise ValueError("Unexpected file in backup")
        raw = base64.b64decode(item["base64"],validate=True)
        if hashlib.sha256(raw).hexdigest() != item["sha256"]:
            raise ValueError("Backup checksum mismatch")
        check_data(name,raw)
        result[name] = raw
    if not result: raise ValueError("Empty backup")
    return result

def restore_new(source, destination, cipher):
    files = read_backup(source,cipher)
    destination = Path(destination)
    destination.mkdir(mode=0o700,parents=False,exist_ok=False)
    try:
        for name,raw in files.items():
            fd = os.open(destination/name,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
            with os.fdopen(fd,"wb") as stream:
                stream.write(raw);stream.flush();os.fsync(stream.fileno())
    except BaseException:
        shutil.rmtree(destination)
        raise
    return list(files)

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("backup","inspect","restore-new"))
    parser.add_argument("source")
    parser.add_argument("destination",nargs="?")
    args=parser.parse_args()
    if args.action == "inspect":
        result = list(read_backup(args.source,key()))
    elif not args.destination:
        parser.error("destination required")
    elif args.action == "backup":
        result = make_backup(args.source,args.destination,key())
    else:
        result = restore_new(args.source,args.destination,key())
    print("Validated files: "+", ".join(result))
