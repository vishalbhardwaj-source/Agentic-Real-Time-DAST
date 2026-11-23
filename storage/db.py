"""
Enterprise Persistence & Historical Metrics Store.
Provides production storage for DAST execution runs, vulnerability findings,
real-time audit event logs, and API inventory snapshots.
Supports SQLite (WAL mode, connection pooling) and external SQL databases.
"""

import os
import json
import time
import sqlite3
import threading
from typing import Dict, Any, List, Optional, Tuple

DB_PATH = os.getenv("VOYAGE_DB_PATH", os.path.join(os.path.dirname(__file__), "..", "voyage_dast.db"))

class DatabaseManager:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = os.path.abspath(db_path)
        self._lock = threading.Lock()
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10.0)
        conn.row_factory = sqlite3.Row
        # Enable WAL mode for high concurrent throughput
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self):
        with self._lock:
            conn = self._get_connection()
            try:
                with conn:
                    # 1. Execution Runs Table
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS execution_runs (
                            run_id TEXT PRIMARY KEY,
                            event_id TEXT NOT NULL,
                            fast_lane_elapsed_sec REAL NOT NULL,
                            deep_lane_elapsed_sec REAL NOT NULL,
                            total_elapsed_sec REAL NOT NULL,
                            candidate_count INTEGER NOT NULL,
                            confirmed_count INTEGER NOT NULL,
                            created_at REAL NOT NULL
                        );
                    """)

                    # 2. Security Findings Table
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS findings (
                            finding_id TEXT PRIMARY KEY,
                            run_id TEXT,
                            vulnerability_type TEXT NOT NULL,
                            title TEXT NOT NULL,
                            endpoint TEXT NOT NULL,
                            severity TEXT NOT NULL,
                            status TEXT NOT NULL DEFAULT 'CONFIRMED',
                            test_id TEXT,
                            description TEXT,
                            oracle_proof_json TEXT,
                            created_at REAL NOT NULL,
                            resolved_at REAL
                        );
                    """)

                    # 3. Gateway Audit Log Table
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS audit_events (
                            event_id TEXT PRIMARY KEY,
                            timestamp REAL NOT NULL,
                            verdict TEXT NOT NULL,
                            method TEXT NOT NULL,
                            url TEXT NOT NULL,
                            status_code INTEGER,
                            latency_ms REAL,
                            persona TEXT,
                            reason TEXT,
                            raw_details_json TEXT
                        );
                    """)

                    # 4. Inferred API Inventory Snapshots Table
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS api_inventory (
                            route TEXT PRIMARY KEY,
                            classification TEXT NOT NULL,
                            last_seen_traffic TEXT,
                            call_count INTEGER DEFAULT 0,
                            security_posture TEXT DEFAULT 'UNTESTED',
                            tested_roles_json TEXT,
                            updated_at REAL NOT NULL
                        );
                    """)
            finally:
                conn.close()

    def record_execution_run(self, run_summary: Dict[str, Any]):
        with self._lock:
            conn = self._get_connection()
            try:
                with conn:
                    conn.execute("""
                        INSERT OR REPLACE INTO execution_runs (
                            run_id, event_id, fast_lane_elapsed_sec, deep_lane_elapsed_sec,
                            total_elapsed_sec, candidate_count, confirmed_count, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        run_summary["run_id"],
                        run_summary.get("event_id", "MANUAL"),
                        run_summary.get("fast_lane_elapsed_sec", 0.0),
                        run_summary.get("deep_lane_elapsed_sec", 0.0),
                        run_summary.get("total_elapsed_sec", 0.0),
                        run_summary.get("candidate_count", 0),
                        run_summary.get("confirmed_count", 0),
                        time.time()
                    ))

                    # Save any findings from this run
                    for f in run_summary.get("confirmed_findings", []):
                        conn.execute("""
                            INSERT OR REPLACE INTO findings (
                                finding_id, run_id, vulnerability_type, title, endpoint,
                                severity, status, test_id, description, oracle_proof_json, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            f["id"],
                            run_summary["run_id"],
                            f.get("type", "UNKNOWN"),
                            f.get("title", f["id"]),
                            f.get("endpoint", ""),
                            f.get("severity", "HIGH"),
                            f.get("status", "CONFIRMED"),
                            f.get("test_id", ""),
                            f.get("description", ""),
                            json.dumps(f.get("oracle_proof", {})),
                            time.time()
                        ))
            finally:
                conn.close()

    def update_finding_status(self, finding_id: str, new_status: str):
        with self._lock:
            conn = self._get_connection()
            try:
                with conn:
                    resolved_at = time.time() if new_status in ["RESOLVED", "AUTO_CLOSED"] else None
                    conn.execute("""
                        UPDATE findings SET status = ?, resolved_at = ? WHERE finding_id = ?
                    """, (new_status, resolved_at, finding_id))
            finally:
                conn.close()

    def record_audit_event(self, event: Dict[str, Any]):
        with self._lock:
            conn = self._get_connection()
            try:
                with conn:
                    conn.execute("""
                        INSERT OR REPLACE INTO audit_events (
                            event_id, timestamp, verdict, method, url,
                            status_code, latency_ms, persona, reason, raw_details_json
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        event.get("event_id", f"evt-{time.time()}"),
                        event.get("timestamp", time.time()),
                        event.get("verdict", "UNKNOWN"),
                        event.get("method", "GET"),
                        event.get("url", ""),
                        event.get("status_code"),
                        event.get("latency_ms", 0.0),
                        event.get("persona"),
                        event.get("reason"),
                        json.dumps(event)
                    ))
            finally:
                conn.close()

    def record_inventory_snapshot(self, inventory: Dict[str, Dict[str, Any]]):
        now = time.time()
        with self._lock:
            conn = self._get_connection()
            try:
                with conn:
                    for route, item in inventory.items():
                        conn.execute("""
                            INSERT OR REPLACE INTO api_inventory (
                                route, classification, last_seen_traffic, call_count,
                                security_posture, tested_roles_json, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (
                            route,
                            item.get("classification", "active"),
                            item.get("last_seen_traffic"),
                            item.get("call_count", 0),
                            item.get("security_posture", "CLEAN"),
                            json.dumps(item.get("tested_roles", [])),
                            now
                        ))
            finally:
                conn.close()

    def get_historical_metrics(self) -> Dict[str, Any]:
        """
        Computes aggregated security metrics, trend lines, and performance stats.
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            
            # Total runs & latencies
            cursor.execute("SELECT COUNT(*), AVG(fast_lane_elapsed_sec), AVG(total_elapsed_sec) FROM execution_runs")
            run_count, avg_fast, avg_total = cursor.fetchone()

            # Findings count by severity & status
            cursor.execute("SELECT severity, COUNT(*) FROM findings GROUP BY severity")
            severity_counts = dict(cursor.fetchall())

            cursor.execute("SELECT status, COUNT(*) FROM findings GROUP BY status")
            status_counts = dict(cursor.fetchall())

            # Audit events count by verdict
            cursor.execute("SELECT verdict, COUNT(*) FROM audit_events GROUP BY verdict")
            verdict_counts = dict(cursor.fetchall())

            # Inventory counts
            cursor.execute("SELECT classification, COUNT(*) FROM api_inventory GROUP BY classification")
            inventory_counts = dict(cursor.fetchall())

            return {
                "total_execution_runs": run_count or 0,
                "avg_fast_lane_sec": round(avg_fast or 0.0, 3),
                "avg_total_pipeline_sec": round(avg_total or 0.0, 3),
                "findings_by_severity": severity_counts,
                "findings_by_status": status_counts,
                "audit_verdicts": verdict_counts,
                "inventory_distribution": inventory_counts
            }
        finally:
            conn.close()

    def get_recent_runs(self, limit: int = 10) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM execution_runs ORDER BY created_at DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_all_findings(self) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM findings ORDER BY created_at DESC")
            rows = cursor.fetchall()
            findings = []
            for r in rows:
                item = dict(r)
                if item.get("oracle_proof_json"):
                    try:
                        item["oracle_proof"] = json.loads(item["oracle_proof_json"])
                    except Exception:
                        item["oracle_proof"] = {}
                findings.append(item)
            return findings
        finally:
            conn.close()

    def get_recent_audit_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM audit_events ORDER BY timestamp DESC LIMIT ?", (limit,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

default_db = DatabaseManager()
