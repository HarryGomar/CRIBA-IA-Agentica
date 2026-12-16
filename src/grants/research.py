"""Operaciones de lectura compartidas por el flujo fijo y las herramientas MCP."""
# ##############################################################################
# ##### EVIDENCIA · operaciones de lectura (Research)                         #####
# ##############################################################################
# Expediente + aviso vigente en la fecha. Detrás de las herramientas MCP y del verificador.

from pathlib import Path
import re
import unicodedata

from .checks import check_rules, triage_rules
from .corpus import Corpus, PAGE_ID
from .dossier import fact
from .models import BudgetTerms, Citation, Dossier

PROJECT_EVIDENCE = "exp:summary:0"
PROJECT_DOCUMENTS = "exp:documents:0"


class Research:
    def __init__(self, dossier: Dossier, corpus: Corpus):
        self.case = dossier
        self.corpus = corpus
        self.opportunity = corpus.opportunity(dossier.opportunity)
        self.notice = self.opportunity.notice_at(dossier.as_of)
        self.active_docs = self.opportunity.documents_at(dossier.as_of)
        self.known_docs = [doc for doc in self.opportunity.documents if doc.available_on <= dossier.as_of]

    @classmethod
    def read(cls, path: Path, corpus: Corpus):
        return cls(Dossier.model_validate_json(path.read_bytes()), corpus)

    def details(self) -> dict:
        deadline_doc, window = self.opportunity.deadline_at(self.case.as_of)
        return {
            "number": self.opportunity.number,
            "title": self.opportunity.title,
            "agency": self.opportunity.agency,
            "as_of": self.case.as_of.isoformat(),
            "active_notice": self.notice.id if self.notice else None,
            "version": self.opportunity.version_at(self.case.as_of),
            "submission_window": window.model_dump(mode="json") if window else None,
            "deadline_source": deadline_doc.id if deadline_doc else None,
            "documents": [
                {
                    **doc.model_dump(mode="json", exclude={"path"}),
                    "applicable": doc in self.active_docs,
                    "sha256": self.corpus.hashes[doc.id],
                }
                for doc in self.known_docs
            ],
        }

    def find_opportunities(self, query: str) -> list[dict]:
        matches = []
        words = query.casefold().split()
        for opportunity in self.corpus.opportunities.values():
            notice = opportunity.notice_at(self.case.as_of)
            text = f"{opportunity.number} {opportunity.title} {opportunity.agency}".casefold()
            if notice and all(word in text for word in words):
                _, window = opportunity.deadline_at(self.case.as_of)
                matches.append({
                    "number": opportunity.number, "title": opportunity.title, "agency": opportunity.agency,
                    "version": opportunity.version_at(self.case.as_of),
                    "deadline": window.closes_on.isoformat() if window else None,
                    "selected": opportunity.number == self.opportunity.number,
                })
        return matches

    def get_dossier(self, keys: list[str] | None = None) -> dict:
        return {
            **self.case.model_dump(mode="json", exclude={"facts"}),
            "fact_keys": sorted(self.case.facts),
            "facts": [fact(self.case, key) for key in dict.fromkeys(keys or [])][:20],
            "project_evidence_id": PROJECT_EVIDENCE,
            "document_evidence_id": PROJECT_DOCUMENTS,
        }

    def search(self, query: str, source_id: str | None = None) -> list[dict]:
        docs = self.active_docs if source_id is None else [doc for doc in self.active_docs if doc.id == source_id]
        return self.corpus.search(docs, query)

    def page(self, source_id: str, page: int, compare_version: bool = False) -> dict | None:
        docs = self.known_docs if compare_version else self.active_docs
        result = self.corpus.read_page(docs, source_id, page)
        if result:
            result["applicable"] = any(doc.id == source_id for doc in self.active_docs)
        return result

    def verify(self, *, triage: bool = False) -> dict:
        evaluate = triage_rules if triage else check_rules
        result = evaluate(self.case, self.opportunity)
        return {**result.model_dump(mode="json"), "minimum_disposition": result.recommendation}

    def review_context(self) -> dict:
        queries = {
            "applicant": "eligible applicants applicant eligibility",
            "scope": "program purpose allowable activities target population",
            "budget": "award ceiling floor cost sharing matching requirements",
            "documents": "application package required documents attachments",
        }
        evidence_by_page = {}
        governing = [doc for doc in self.active_docs if doc.kind != "attachment"]
        for topic, query in queries.items():
            documents = self.active_docs if topic == "documents" else governing
            for item in self.corpus.search(documents, query, limit=2):
                identifier = item["citation"]["id"]
                if identifier not in evidence_by_page:
                    evidence_by_page[identifier] = {
                        "citation": item["citation"],
                        "excerpts": [
                            {"number": index, "text": text}
                            for index, text in enumerate(excerpts(item["text"]), start=1)
                        ],
                        "topics": [],
                    }
                evidence_by_page[identifier]["topics"].append(topic)
        return {
            "opportunity": self.details(),
            "dossier": self.get_dossier(sorted(self.case.facts)[:20]),
            "conditions": self.verify(triage=True),
            "evidence": list(evidence_by_page.values()),
        }

    def verify_budget(self, terms: BudgetTerms) -> dict:
        requested = fact(self.case, "request_usd")
        match = fact(self.case, "match_usd")
        records = [requested, match]
        value = requested["value"]
        base = value
        if terms.match_excluded_costs_field:
            excluded = fact(self.case, terms.match_excluded_costs_field)
            records.append(excluded)
            cost = excluded["value"]
            base = value - cost if type(value) is int and type(cost) is int and 0 <= cost <= value else None
        required = None
        status = "pendiente"
        if type(value) is int and value > 0 and base is not None:
            rate = terms.match_basis_points
            divisor = 10_000 - rate if terms.match_basis == "total" else 10_000
            required = (base * rate + divisor - 1) // divisor
            within_range = (terms.minimum_usd or 0) <= value and (
                terms.ceiling_usd is None or value <= terms.ceiling_usd
            )
            enough_match = not required or (type(match["value"]) is int and match["value"] >= required)
            if within_range and enough_match:
                status = "cumple"
        return {
            "status": status,
            "required_match_usd": required,
            "citations": [
                item["citation"]["id"] for record in records for item in record["observations"]
            ],
        }

    def verified_quote(self, evidence_id: str, quote: str, *, governing: bool = False) -> bool:
        match = PAGE_ID.fullmatch(evidence_id)
        if not match:
            return False
        source_id, page = match.groups()
        if governing and not any(doc.id == source_id and doc.kind != "attachment" for doc in self.active_docs):
            return False
        record = self.page(source_id, int(page))
        normalized = normalize(quote)
        return bool(len(normalized) >= 16 and record and normalized in normalize(record["text"]))

    def complete_excerpt(self, evidence_id: str, quote: str) -> str:
        """Finish a clipped sentence on its own page, preserving the exact literal."""
        match = PAGE_ID.fullmatch(evidence_id)
        if not match or quote.rstrip().endswith((".", "!", "?", ":", ";")):
            return quote
        source_id, page = match.groups()
        record = self.page(source_id, int(page))
        text = " ".join(record["text"].split()) if record else ""
        quote = " ".join(quote.split())
        start = text.find(quote)
        if start < 0 or text.find(quote, start + len(quote)) >= 0:
            return quote
        following = text[start + len(quote):][:min(90, 450 - len(quote))]
        if not following or (following[0].isspace() and following.lstrip()[:1].isupper()):
            return quote
        ending = re.search(r"[.!?](?=\s|$)", following)
        return quote + following[:ending.end()] if ending else quote

    def citation(self, evidence_id: str) -> Citation | None:
        if evidence_id == PROJECT_EVIDENCE:
            return Citation(id=evidence_id, title="Descripción del proyecto", available_on=self.case.as_of)
        if evidence_id == PROJECT_DOCUMENTS:
            return Citation(id=evidence_id, title="Inventario documental del expediente", available_on=self.case.as_of)
        match = PAGE_ID.fullmatch(evidence_id)
        if match:
            source_id, page = match.groups()
            record = self.page(source_id, int(page), compare_version=True)
            return Citation.model_validate(record["citation"]) if record and record["has_text"] else None
        prefix, _, rest = evidence_id.partition(":")
        if prefix == "exp":
            key, _, _ = rest.partition(":")
            for observation in fact(self.case, key)["observations"]:
                if observation["citation"]["id"] == evidence_id:
                    return Citation.model_validate(observation["citation"])
        return None


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def excerpts(text: str) -> list[str]:
    passages = []
    for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text):
        remaining = sentence.strip()
        while len(remaining) > 450:
            cut = remaining.rfind(" ", 0, 450)
            cut = cut if cut >= 16 else 450
            passages.append(remaining[:cut])
            remaining = remaining[cut:].strip()
        if len(remaining) >= 16:
            passages.append(remaining)
    return passages
