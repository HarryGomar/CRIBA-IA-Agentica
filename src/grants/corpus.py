"""Catálogo congelado e índice de texto por página."""
# ##############################################################################
# ##### EVIDENCIA · catálogo congelado e índice SQLite FTS5                   #####
# ##############################################################################
# Avisos, enmiendas y PDFs por página. notice_at/documents_at eligen la versión
# vigente en la fecha del expediente; search ordena con BM25. Lo usan research y MCP.

from contextlib import closing
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
from tempfile import NamedTemporaryFile
from typing import Literal

from pydantic import Field, TypeAdapter, model_validator
from pypdf import PdfReader

from .models import Citation, INDEX, ROOT, Record

INDEX_VERSION = b"2"
PAGE_ID = re.compile(r"([0-9]+):p([1-9][0-9]{0,4})$")
STOP_WORDS = frozenset(
    "a an and are as at by can for from how in is it of on only or the to was what when where who with".split()
)


class SubmissionWindow(Record):
    opens_on: date
    closes_on: date
    time_et: str
    page: int = Field(default=1, ge=1)
    confirmed: bool = True

    @model_validator(mode="after")
    def check_dates(self):
        if self.opens_on > self.closes_on:
            raise ValueError("La ventana no puede cerrar antes de abrir.")
        return self


class Document(Record):
    id: str
    name: str
    kind: Literal["notice", "amendment", "attachment"]
    version: str
    available_on: date
    path: str
    url: str
    deadline: date | None = None
    deadline_time_et: str | None = None
    deadline_page: int = Field(default=1, ge=1)
    windows: list[SubmissionWindow] = Field(default_factory=list)
    sections: dict[int, str] = Field(default_factory=dict)

    def submission_windows(self) -> list[SubmissionWindow]:
        if self.windows:
            return sorted(self.windows, key=lambda item: item.opens_on)
        if self.deadline and self.deadline_time_et:
            return [SubmissionWindow(
                opens_on=self.available_on, closes_on=self.deadline,
                time_et=self.deadline_time_et, page=self.deadline_page,
            )]
        return []


class Opportunity(Record):
    number: str
    grants_gov_id: int | None
    title: str
    agency: str
    family: str
    documents: list[Document]

    def notice_at(self, as_of: date) -> Document | None:
        notices = [
            doc for doc in self.documents if doc.kind == "notice" and doc.available_on <= as_of
        ]
        return max(notices, key=lambda doc: doc.available_on, default=None)

    def documents_at(self, as_of: date) -> list[Document]:
        notice = self.notice_at(as_of)
        if not notice:
            return []
        return [notice, *(
            doc for doc in self.documents if doc.available_on <= as_of
            and (doc.kind == "attachment" or (doc.kind == "amendment" and doc.available_on >= notice.available_on))
        )]

    def version_at(self, as_of: date) -> str | None:
        controlling = [doc.version for doc in self.documents_at(as_of) if doc.kind != "attachment"]
        return " + ".join(controlling) if controlling else None

    def deadline_at(self, as_of: date) -> tuple[Document | None, SubmissionWindow | None]:
        controlling = [doc for doc in self.documents_at(as_of) if doc.kind != "attachment"]
        for doc in sorted(controlling, key=lambda item: item.available_on, reverse=True):
            windows = doc.submission_windows()
            if windows:
                return doc, next((item for item in windows if item.closes_on >= as_of), windows[-1])
        return None, None


class Corpus:
    def __init__(self, root: Path = ROOT, index: Path = INDEX):
        self.root = root.resolve()
        self.index = index
        catalog = (root / "sources" / "corpus.json").read_bytes()
        manifest = json.loads((root / "sources" / "manifest.json").read_bytes())
        opportunities = TypeAdapter(list[Opportunity]).validate_python(
            json.loads(catalog)["opportunities"]
        )
        self.opportunities = {opp.number: opp for opp in opportunities}
        self.documents = {doc.id: doc for opp in opportunities for doc in opp.documents}
        if len(self.opportunities) != len(opportunities) or len(self.documents) != sum(
            len(opp.documents) for opp in opportunities
        ):
            raise ValueError("Hay convocatorias o documentos duplicados en el catálogo.")
        entries = {item["path"]: item for item in manifest["files"]}
        self.hashes = {doc.id: entries[doc.path]["sha256"] for doc in self.documents.values()}
        if len(set(self.hashes.values())) != len(self.hashes):
            raise ValueError("El catálogo incluye copias idénticas de un mismo PDF.")
        self.retrieval_dates = {doc.id: entries[doc.path].get("retrieved_on") for doc in self.documents.values()}
        self.fingerprint = hashlib.sha256(
            INDEX_VERSION + catalog + json.dumps(self.hashes, sort_keys=True).encode()
        ).hexdigest()

    def opportunity(self, number: str) -> Opportunity:
        try:
            return self.opportunities[number.upper()]
        except KeyError as exc:
            raise ValueError(f"Convocatoria fuera del catálogo local: {number}") from exc

    def ingest(self) -> dict:
        self.index.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=self.index.parent, suffix=".sqlite3", delete=False) as temp:
            pending = Path(temp.name)
        empty_pages = []
        page_count = 0
        try:
            with closing(sqlite3.connect(pending)) as conn, conn:
                conn.executescript("""
                    CREATE TABLE metadata (fingerprint TEXT NOT NULL);
                    CREATE TABLE pages (
                        doc TEXT NOT NULL, page INTEGER NOT NULL, body TEXT NOT NULL,
                        PRIMARY KEY (doc, page)
                    );
                    CREATE VIRTUAL TABLE chunks USING fts5(
                        doc UNINDEXED, page UNINDEXED, body,
                        tokenize='unicode61 remove_diacritics 2'
                    );
                """)
                conn.execute("INSERT INTO metadata VALUES (?)", (self.fingerprint,))
                for doc in self.documents.values():
                    path = (self.root / doc.path).resolve()
                    if not path.is_relative_to(self.root / "data" / "raw"):
                        raise ValueError(f"Ruta de documento inválida: {doc.path}")
                    raw = path.read_bytes()
                    if hashlib.sha256(raw).hexdigest() != self.hashes[doc.id]:
                        raise ValueError(f"El SHA-256 de {doc.path} difiere del manifiesto.")
                    for number, page in enumerate(PdfReader(io.BytesIO(raw)).pages, start=1):
                        body = " ".join(page.extract_text().split())
                        page_count += 1
                        if not body:
                            empty_pages.append(f"{doc.id}:p{number}")
                        conn.execute("INSERT INTO pages VALUES (?, ?, ?)", (doc.id, number, body))
                        words = body.split()
                        for start in range(0, len(words), 165):
                            chunk = " ".join(words[start:start + 210])
                            conn.execute("INSERT INTO chunks VALUES (?, ?, ?)", (doc.id, number, chunk))
                            if start + 210 >= len(words):
                                break
            pending.replace(self.index)
        finally:
            pending.unlink(missing_ok=True)
        return {
            "opportunities": len(self.opportunities), "documents": len(self.documents),
            "pages": page_count, "pages_without_text": empty_pages,
        }

    def connect(self) -> sqlite3.Connection:
        if not self.index.is_file():
            raise ValueError("Falta el índice de evidencia. Ejecuta grants ingest.")
        conn = sqlite3.connect(f"{self.index.resolve().as_uri()}?mode=ro", uri=True)
        try:
            if conn.execute("SELECT fingerprint FROM metadata").fetchone() != (self.fingerprint,):
                raise ValueError("Cambió el corpus. Ejecuta grants ingest para regenerar el índice.")
        except (sqlite3.Error, ValueError):
            conn.close()
            raise
        return conn

    def citation(self, doc: Document, page: int) -> Citation:
        return Citation(
            id=f"{doc.id}:p{page}", title=doc.name, available_on=doc.available_on,
            section=doc.sections.get(page), url=doc.url, version=doc.version, pdf_page=page,
            sha256=self.hashes[doc.id], retrieved_on=self.retrieval_dates[doc.id],
        )

    def read_page(self, allowed: list[Document], source_id: str, page: int) -> dict | None:
        doc = next((item for item in allowed if item.id == source_id), None)
        if not doc or not 1 <= page <= 99_999:
            return None
        with closing(self.connect()) as conn:
            row = conn.execute(
                "SELECT body FROM pages WHERE doc = ? AND page = ?", (source_id, page)
            ).fetchone()
        if row is None:
            return None
        return {
            "citation": self.citation(doc, page).model_dump(mode="json"),
            "text": row[0][:12_000],
            "has_text": bool(row[0]),
        }

    def policy_pages(self, documents: list[Document], *, offset: int = 0, limit: int | None = None) -> list[dict]:
        """Read the applicable notices and amendments, including their instructions and annexes."""
        sources = {document.id: document.kind for document in documents if document.kind != "attachment"}
        if not sources:
            return []
        placeholders = ",".join("?" for _ in sources)
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"SELECT doc, page, body FROM pages WHERE doc IN ({placeholders}) AND body <> '' "
                "ORDER BY doc, page LIMIT ? OFFSET ?", (*sources, -1 if limit is None else limit, offset),
            ).fetchall()
        return [{"id": f"{doc}:p{page}", "kind": sources[doc], "page": page, "text": body[:12_000]}
                for doc, page, body in rows]

    def search(self, allowed: list[Document], query: str, limit: int = 5) -> list[dict]:
        words = list(dict.fromkeys(
            word for word in re.findall(r"[^\W_]+", query[:350].casefold()) if word not in STOP_WORDS
        ))[:12]
        if not allowed or not words:
            return []
        phrases = [
            " ".join(words[start:start + size])
            for size in (2, 3)
            for start in range(len(words) - size + 1)
        ]
        # Phrase matches add weight without dropping results that use slightly different wording.
        fts_query = " OR ".join(f'"{term}"' for term in [*words, *phrases])
        docs = {doc.id: doc for doc in allowed}
        placeholders = ",".join("?" for _ in docs)
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"""SELECT doc, page, body FROM chunks
                    WHERE chunks MATCH ? AND doc IN ({placeholders})
                    ORDER BY bm25(chunks), doc, page, rowid LIMIT 60""",
                (fts_query, *docs),
            ).fetchall()
        results = {}
        for doc_id, page, body in rows:
            citation = self.citation(docs[doc_id], page)
            results.setdefault(citation.id, {"citation": citation.model_dump(mode="json"), "text": body})
        return list(results.values())[:max(1, min(limit, 8))]
