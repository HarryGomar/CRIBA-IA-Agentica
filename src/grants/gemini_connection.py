"""Conexión a Gemini mediante AI Studio o credenciales de Google Cloud."""
# ##############################################################################
# ##### MODELO · conexión a Gemini (AI Studio o Google Cloud)                 #####
# ##############################################################################
# La clave entra por variable de entorno; nunca está en el código.
# RequestPacer espacia llamadas; ModelServiceError convierte 429/503 en un error claro.

import asyncio
import math
import os
from threading import Lock
import time

from google import genai
from google.auth.exceptions import DefaultCredentialsError
from google.genai import errors, types

DEFAULT_MODEL = "gemini-3.6-flash"
SERVICE_CODES = {
    "INVALID_ARGUMENT": 400,
    "UNAUTHENTICATED": 401,
    "PERMISSION_DENIED": 403,
    "NOT_FOUND": 404,
    "RESOURCE_EXHAUSTED": 429,
    "INTERNAL": 500,
    "UNAVAILABLE": 503,
    "DEADLINE_EXCEEDED": 504,
}


class RequestPacer:
    """Espacia las solicitudes de ambos roles y modos en una evaluación."""

    def __init__(self, requests_per_minute: int):
        if requests_per_minute < 1:
            raise ValueError("El límite de solicitudes por minuto debe ser positivo.")
        self.interval = 60 / requests_per_minute
        self.next_request = 0.0
        self.lock = Lock()

    async def wait(self) -> None:
        while True:
            with self.lock:
                now = time.monotonic()
                delay = self.next_request - now
                if delay <= 0:
                    self.next_request = now + self.interval
                    return
            await asyncio.sleep(delay)

    def defer(self, seconds: float) -> None:
        with self.lock:
            self.next_request = max(self.next_request, time.monotonic() + seconds)


class ModelServiceError(ValueError):
    def __init__(self, code: int, *, retry_after_seconds: float | None = None,
                 quotas: dict[str, int | None] | None = None, request_issue: str | None = None):
        self.code = code
        self.retry_after_seconds = retry_after_seconds
        self.quotas = quotas or {}
        description = {
            400: "Revisa las credenciales y el identificador del modelo.",
            401: "Google no aceptó las credenciales.",
            403: "El proyecto o la cuenta no tiene acceso al modelo.",
            404: "El modelo no está disponible con esta conexión.",
            429: "Se agotó temporalmente la cuota de Gemini para este proyecto.",
        }.get(code, "Revisa la disponibilidad del servicio de Gemini.")
        super().__init__(f"Gemini HTTP {code}. {request_issue or description}")

    @classmethod
    def from_api_error(cls, error: errors.APIError) -> "ModelServiceError":
        delay = None
        quotas = {}
        payload = error.details if isinstance(error.details, dict) else {}
        for detail in payload.get("error", payload).get("details", []):
            kind = detail.get("@type", "").rsplit("/", 1)[-1]
            if kind == "google.rpc.RetryInfo":
                delay = seconds(detail.get("retryDelay"))
            if kind == "google.rpc.QuotaFailure":
                for violation in detail.get("violations", []):
                    identifier = violation.get("quotaId", "").casefold()
                    period = "minute" if "perminute" in identifier else "day" if "perday" in identifier else None
                    if period:
                        unit = "tokens" if "tokens" in identifier else "requests"
                        value = str(violation.get("quotaValue", ""))
                        quotas[f"{unit}_per_{period}"] = int(value) if value.isascii() and value.isdecimal() else None
        if delay is None and error.response is not None:
            delay = seconds(error.response.headers.get("Retry-After"))
        request_issue = None
        if error.code == 400:
            message = str(error.message or "").casefold()
            categories = (
                (("schema", "additionalproperties", "json"), "El servicio rechazó el formato estructurado."),
                (("thinking", "sampling", "temperature"), "El servicio rechazó la configuración de generación."),
                (("contents", "content", "role"), "El servicio rechazó el contenido o su rol."),
                (("max_output", "token limit"), "El servicio rechazó el límite de tokens."),
            )
            request_issue = next((label for terms, label in categories if any(term in message for term in terms)), None)
        return cls(error.code, retry_after_seconds=delay, quotas=quotas, request_issue=request_issue)


def seconds(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        delay = float(value.removesuffix("s"))
    except (AttributeError, ValueError):
        return None
    return delay if math.isfinite(delay) and delay >= 0 else None


def cloud_selected() -> bool:
    flag = os.environ.get("GOOGLE_GENAI_USE_ENTERPRISE", os.environ.get("GOOGLE_GENAI_USE_VERTEXAI", ""))
    return flag.casefold() in ("true", "1")


def require_model_credentials() -> None:
    if cloud_selected() or os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY"):
        return
    raise ValueError("Configura Gemini en la sesión con la clave de AI Studio o con cuentas de Google Cloud.")


def check_model(model: str) -> dict:
    require_model_credentials()
    try:
        with genai.Client(http_options=types.HttpOptions(timeout=25_000)) as client:
            available = client.models.get(model=model)
    except DefaultCredentialsError as exc:
        raise ValueError("Google Cloud requiere credenciales de aplicación para esta sesión.") from exc
    except errors.APIError as exc:
        raise ModelServiceError.from_api_error(exc) from None
    return {
        "connection": "google_cloud" if cloud_selected() else "gemini_developer_api",
        "model": model,
        "resolved_model": available.name,
    }
