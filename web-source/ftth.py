"""Versioned desired-state inventory. No live OLT command is generated or sent."""
import csv
import io
import json
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from flask import Blueprint, jsonify, request, Response, abort
from cryptography.fernet import Fernet
import os

bp = Blueprint("ftth", __name__)
KINDS = {
    "vlan": {"vlan": (1, 4094)},
    "dba": {"profile": (0, 65535), "assured_kbps": (0, 10000000), "max_kbps": (1, 10000000)},
    "line": {"profile": (0, 65535), "dba": "dba", "tcont": (0, 255), "gem": (0, 4095)},
    "service": {"profile": (0, 65535), "ethernet_ports": (0, 32)},
    "traffic": {"profile": (0, 65535), "up_kbps": (1, 10000000), "down_kbps": (1, 10000000)},
    "plan": {"vlan": "vlan", "line": "line", "service": "service", "traffic": "traffic"},
    "subscriber": {"plan": "plan", "sn": "sn", "fsp": "fsp", "ont_id": (0, 127)},
}
class Conflict(Exception):
    pass

def database():
    from app import DEVICE_FILE
    path = Path(os.environ.get("OLT_FTTH_DB", str(DEVICE_FILE.with_name("ftth.sqlite3"))))
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
    os.close(fd)
    db = sqlite3.connect(path, timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS revisions (id INTEGER PRIMARY KEY, device TEXT NOT NULL, created INTEGER NOT NULL, action TEXT NOT NULL, data TEXT NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS rev_device ON revisions(device,id)")
    return db

def current(db, device):
    row = db.execute("SELECT id,data FROM revisions WHERE device=? ORDER BY id DESC LIMIT 1", (device,)).fetchone()
    return (row[0], json.loads(row[1])) if row else (0, [])

def validate(items):
    if not isinstance(items, list) or len(items) > 20000:
        raise ValueError("Invalid catalog size")
    by_key = {}
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Invalid record")
        kind, key = item.get("kind"), item.get("key")
        if kind not in KINDS or not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", key):
            raise ValueError("Invalid kind or key")
        if (kind,key) in by_key:
            raise ValueError("Duplicate record")
        if set(item) != {"kind", "key", "name", *KINDS[kind]} or not isinstance(item["name"], str) or not 1 <= len(item["name"]) <= 120:
            raise ValueError("Invalid fields")
        by_key[kind,key] = item
        for field, rule in KINDS[kind].items():
            val = item[field]
            if isinstance(rule, tuple):
                if type(val) is not int or not rule[0] <= val <= rule[1]:
                    raise ValueError("Invalid " + field)
            elif rule == "sn":
                if not isinstance(val,str) or not re.fullmatch(r"[0-9A-F]{16}", val):
                    raise ValueError("SN must be 16 uppercase hex digits")
            elif rule == "fsp":
                if not isinstance(val,str) or not re.fullmatch(r"0/(?:[0-5])/(?:[0-9]|1[0-5])", val):
                    raise ValueError("Invalid MA5683T GPON location")
            elif not isinstance(val, str):
                raise ValueError("Invalid reference")
        if kind == "dba" and item["assured_kbps"] > item["max_kbps"]:
            raise ValueError("Assured bandwidth exceeds maximum")
        unique = (kind,item.get("profile",item.get("vlan"))) if kind in ("vlan","dba","line","service","traffic") else None
        if unique:
            if unique in seen: raise ValueError("Duplicate profile or VLAN number")
            seen.add(unique)
        if kind == "subscriber":
            for marker in (("sn",item["sn"]), ("location",item["fsp"],item["ont_id"])):
                if marker in seen: raise ValueError("Duplicate subscriber serial or location")
                seen.add(marker)
    for item in items:
        for field, rule in KINDS[item["kind"]].items():
            if isinstance(rule,str) and rule in KINDS and (rule,item[field]) not in by_key:
                raise ValueError("Missing referenced " + rule)
    return items

def write_revision(db, device, expected, items, action):
    db.execute("BEGIN IMMEDIATE")
    rev, _ = current(db, device)
    if type(expected) is not int or expected != rev:
        raise Conflict("Catalog changed; reload before saving")
    validate(items)
    cur = db.execute("INSERT INTO revisions(device,created,action,data) VALUES(?,?,?,?)",
                     (device,int(time.time()),action,json.dumps(items,ensure_ascii=False)))
    db.commit()
    return cur.lastrowid

def known(device):
    from app import load_devices
    if not any(d.get("id") == device for d in load_devices()):
        abort(404)

@bp.errorhandler(Conflict)
def conflict(exc):
    return jsonify(error=str(exc)), 409

@bp.get("/api/ftth/schema")
def schema():
    return jsonify(kinds=KINDS, mode="draft-only")

@bp.get("/api/ftth/<device>")
def read(device):
    known(device)
    with closing(database()) as db:
        rev, data = current(db, device)
        history = db.execute("SELECT id,created,action FROM revisions WHERE device=? ORDER BY id DESC LIMIT 100",(device,)).fetchall()
    return jsonify(revision=rev, items=data, history=history, mode="draft-only")

@bp.put("/api/ftth/<device>")
def store(device):
    known(device)
    d = request.get_json()
    with closing(database()) as db:
        revision = write_revision(db, device,d.get("revision"),d.get("items"),"edit")
    return jsonify(revision=revision, mode="draft-only")

@bp.get("/api/ftth/<device>/revision/<int:revision>")
def preview(device, revision):
    known(device)
    with closing(database()) as db:
        row = db.execute("SELECT data FROM revisions WHERE device=? AND id=?",(device,revision)).fetchone()
    if not row: abort(404)
    return jsonify(items=json.loads(row[0]), revision=revision, mode="draft-only")

@bp.post("/api/ftth/<device>/rollback")
def rollback(device):
    known(device)
    d = request.get_json()
    if d.get("confirm") != "ROLLBACK LOCAL ONLY": raise ValueError("Explicit local rollback confirmation required")
    with closing(database()) as db:
        row = db.execute("SELECT data FROM revisions WHERE device=? AND id=?",(device,d.get("target"))).fetchone()
        if not row: abort(404)
        revision = write_revision(db,device,d.get("revision"),json.loads(row[0]),"rollback")
    return jsonify(revision=revision, mode="draft-only")

@bp.get("/api/ftth/<device>/report.csv")
def report(device):
    known(device)
    with closing(database()) as db:
        _, items = current(db,device)
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["key","name","serial","fsp","ont_id","plan"])
    def safe(value):
        value = str(value)
        return "'" + value if value.lstrip().startswith(("=","+","-","@","\t","\r")) else value
    for item in items:
        if item["kind"] == "subscriber":
            writer.writerow([safe(item[k]) for k in ("key","name","sn","fsp","ont_id","plan")])
    return Response("\ufeff"+stream.getvalue(), mimetype="text/csv", headers={"Content-Disposition":"attachment; filename=subscribers.csv"})

def cipher():
    key = os.environ.get("OLT_BACKUP_KEY")
    if not key: raise ValueError("Configure OLT_BACKUP_KEY")
    return Fernet(key.encode())

@bp.get("/api/ftth/<device>/backup")
def backup(device):
    known(device)
    with closing(database()) as db:
        rev, items = current(db,device)
    token = cipher().encrypt(json.dumps({"schema":1,"device":device,"revision":rev,"items":items},ensure_ascii=False).encode())
    return Response(token,mimetype="application/octet-stream",headers={"Content-Disposition":"attachment; filename=ftth-backup.enc"})

@bp.post("/api/ftth/<device>/restore")
def restore(device):
    from cryptography.fernet import InvalidToken
    known(device)
    d = request.get_json()
    try:
        payload = json.loads(cipher().decrypt(d.get("token","").encode()))
    except (InvalidToken, ValueError, AttributeError):
        raise ValueError("Invalid backup or key") from None
    if payload.get("schema") != 1 or payload.get("device") != device:
        raise ValueError("Backup belongs to a different device or schema")
    items = validate(payload["items"])
    if d.get("confirm") != "RESTORE LOCAL ONLY":
        return jsonify(items=items, mode="preview-only")
    with closing(database()) as db:
        revision = write_revision(db,device,d.get("revision"),items,"restore")
    return jsonify(revision=revision,mode="draft-only")
