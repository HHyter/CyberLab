"""SQLite persistence and initial demo data."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .config import CONFIG_DIR, DATA_DIR, DB_PATH


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(path: Path, fallback):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback


def connect_db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    return db


@contextmanager
def db_session():
    db = connect_db()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def initialize_db() -> None:
    inventory = read_json(CONFIG_DIR / "inventory.json", [])
    demo_alerts = read_json(CONFIG_DIR / "demo_alerts.json", [])
    with db_session() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS vms (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, hypervisor TEXT NOT NULL,
                os TEXT NOT NULL, role TEXT NOT NULL, state TEXT NOT NULL,
                cpu INTEGER NOT NULL DEFAULT 2, memory_gb INTEGER NOT NULL DEFAULT 4,
                ip_address TEXT NOT NULL DEFAULT '',
                ref TEXT NOT NULL DEFAULT '', network TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT, source_key TEXT UNIQUE,
                source TEXT NOT NULL, agent TEXT NOT NULL, rule_id TEXT NOT NULL,
                level INTEGER NOT NULL, description TEXT NOT NULL,
                source_ip TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open'
            );
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, actor TEXT NOT NULL,
                action TEXT NOT NULL, target TEXT NOT NULL, detail TEXT NOT NULL, created_at TEXT NOT NULL
            );
            """
        )
        columns = {row["name"] for row in db.execute("PRAGMA table_info(vms)")}
        if "ip_address" not in columns:
            db.execute("ALTER TABLE vms ADD COLUMN ip_address TEXT NOT NULL DEFAULT ''")
        for vm in inventory:
            db.execute(
                """INSERT INTO vms
                (id,name,hypervisor,os,role,state,cpu,memory_gb,ip_address,ref,network,updated_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name, hypervisor=excluded.hypervisor, os=excluded.os,
                    role=excluded.role, cpu=excluded.cpu, memory_gb=excluded.memory_gb,
                    ip_address=excluded.ip_address, ref=excluded.ref, network=excluded.network""",
                (
                    vm["id"], vm["name"], vm["hypervisor"], vm["os"], vm["role"],
                    vm.get("state", "unknown"), vm.get("cpu", 2), vm.get("memory_gb", 4),
                    vm.get("ip_address", ""), vm.get("ref", ""), vm.get("network", ""), utc_now(),
                ),
            )
        if db.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 0:
            for alert in demo_alerts:
                db.execute(
                    """INSERT INTO alerts
                    (source_key,source,agent,rule_id,level,description,source_ip,created_at,status)
                    VALUES (?,?,?,?,?,?,?,?,?)""",
                    (
                        f"demo:{alert['id']}", "Demo", alert["agent"], alert["rule_id"],
                        alert["level"], alert["description"], alert.get("source_ip", ""),
                        alert["created_at"], alert.get("status", "open"),
                    ),
                )
        else:
            for alert in demo_alerts:
                db.execute(
                    """UPDATE alerts SET agent=?,rule_id=?,level=?,description=?,source_ip=?,created_at=?
                    WHERE source_key=?""",
                    (
                        alert["agent"], alert["rule_id"], alert["level"], alert["description"],
                        alert.get("source_ip", ""), alert["created_at"], f"demo:{alert['id']}",
                    ),
                )
        if db.execute("SELECT COUNT(*) FROM audit_logs").fetchone()[0] == 0:
            db.execute(
                "INSERT INTO audit_logs(actor,action,target,detail,created_at) VALUES(?,?,?,?,?)",
                ("system", "system.start", "CyberLab Manager", "Khởi tạo nhật ký kiểm toán", utc_now()),
            )


def record_audit(actor: str, action: str, target: str, detail: str) -> None:
    with db_session() as db:
        db.execute(
            "INSERT INTO audit_logs(actor,action,target,detail,created_at) VALUES(?,?,?,?,?)",
            (actor, action, target, detail, utc_now()),
        )
