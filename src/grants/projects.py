"""Registro local atómico del proyecto y sus tareas tras aprobación."""
# ##############################################################################
# ##### ÚNICA ESCRITURA · proyecto aprobado (crear_proyecto de CRIBA)         #####
# ##############################################################################
# Draft = dictamen + sha256. require_approvable: «preparar», tareas y todo «cumple».
# create_project: una transacción SQLite (approvals → projects → tasks), sin duplicados.

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Literal

from .checks import WORC7_AWARD_MAX, WORC7_AWARD_MIN, WORC7_NOTICE
from .models import Digest, Record, Report, canonical, content_id


class Draft(Record):
    schema_version: Literal[1] = 1
    sha256: Digest
    report: Report

    @classmethod
    def of(cls, report: Report):
        return cls(sha256=content_id(report), report=report)

    def require_intact(self) -> None:
        if self.sha256 != content_id(self.report):
            raise ValueError("El contenido del borrador cambió. Genera un borrador nuevo para revisar.")


SCHEMA = (
    """CREATE TABLE IF NOT EXISTS approvals (
        content_id TEXT PRIMARY KEY, approved_by TEXT NOT NULL, approved_at TEXT NOT NULL,
        payload TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY, content_id TEXT NOT NULL UNIQUE REFERENCES approvals(content_id),
        dossier_id TEXT NOT NULL, opportunity TEXT NOT NULL, title TEXT NOT NULL,
        synthetic INTEGER NOT NULL, UNIQUE(dossier_id, opportunity)
    )""",
    """CREATE TABLE IF NOT EXISTS tasks (
        project_id INTEGER NOT NULL REFERENCES projects(id), position INTEGER NOT NULL,
        title TEXT NOT NULL, owner TEXT NOT NULL, PRIMARY KEY(project_id, position)
    )""",
)


# Candado del código (además de la tarjeta de ADK): solo «preparar» con todo «cumple».
def require_approvable(draft: Draft) -> None:
    draft.require_intact()
    report = draft.report
    if (
        report.recommendation != "preparar" or not report.tasks or not report.notice_id
        or report.request_usd is None or not report.checks
        or any(check.status != "cumple" for check in report.checks)
    ):
        raise ValueError("La creación requiere un dictamen preparar, tareas y condiciones comprobadas.")
    if report.notice_id == WORC7_NOTICE and not WORC7_AWARD_MIN <= report.request_usd <= WORC7_AWARD_MAX:
        raise ValueError("El monto de WORC está fuera del rango publicado. Revisa el presupuesto.")


# Escribe aprobación, proyecto y tareas en una sola transacción.
def create_project(
    path: Path, draft: Draft, *, approved_digest: str, approved_by: str
) -> tuple[int, bool]:
    require_approvable(draft)
    if approved_digest != draft.sha256 or not approved_by.strip():
        raise ValueError("La aprobación debe identificar a la persona y el contenido exacto revisado.")
    report = draft.report
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=15)) as conn, conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("BEGIN IMMEDIATE")
        for statement in SCHEMA:
            conn.execute(statement)
        existing = conn.execute(
            "SELECT id, content_id FROM projects WHERE dossier_id = ? AND opportunity = ?",
            (report.dossier_id, report.opportunity),
        ).fetchone()
        if existing:
            if existing[1] != draft.sha256:
                raise ValueError("Ya existe un proyecto distinto para este expediente y convocatoria.")
            return existing[0], False
        conn.execute(
            "INSERT INTO approvals VALUES (?, ?, ?, ?)",
            (draft.sha256, approved_by.strip(), datetime.now(timezone.utc).isoformat(), canonical(report)),
        )
        project = conn.execute(
            """INSERT INTO projects (content_id, dossier_id, opportunity, title, synthetic)
               VALUES (?, ?, ?, ?, ?)""",
            (draft.sha256, report.dossier_id, report.opportunity, report.project_title, report.synthetic),
        )
        conn.executemany(
            "INSERT INTO tasks VALUES (?, ?, ?, ?)",
            [(project.lastrowid, i, task.title, task.owner) for i, task in enumerate(report.tasks, start=1)],
        )
        return project.lastrowid, True


def list_projects(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        projects = conn.execute("""
            SELECT p.id, p.opportunity, p.title, p.synthetic, a.approved_by, a.approved_at, p.content_id
            FROM projects AS p JOIN approvals AS a USING (content_id) ORDER BY p.id
        """).fetchall()
        return [
            {**dict(row), "tasks": [
                dict(task) for task in conn.execute(
                    "SELECT title, owner FROM tasks WHERE project_id = ? ORDER BY position", (row["id"],)
                )
            ]}
            for row in projects
        ]
