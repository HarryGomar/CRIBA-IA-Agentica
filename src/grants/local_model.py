"""Adaptador ADK para evaluar el mismo flujo con un modelo local de llama.cpp."""
# ##############################################################################
# ##### MODELO · alternativa local (llama.cpp)                                #####
# ##############################################################################
# Corre el mismo Workflow con un modelo local; traduce el esquema a gramática JSON.

from collections.abc import AsyncGenerator
import json
from urllib.request import Request, urlopen

import asyncio
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types


def local_endpoint(port: int) -> str:
    if not 1 <= port <= 65_535:
        raise ValueError("Indica el puerto de un servidor local.")
    return f"http://127.0.0.1:{port}/v1"


def check_local_model(model: str, port: int) -> dict:
    with urlopen(f"{local_endpoint(port)}/models", timeout=8) as response:
        models = json.load(response)["data"]
    if not any(item["id"] == model for item in models):
        raise ValueError("El servidor local no anuncia el modelo solicitado.")
    return {"connection": "llama_cpp_local", "model": model}


def local_schema(schema: dict) -> dict:
    """Translate the ADK validation schema to a strict JSON grammar."""
    spec = dict(schema)
    if spec.pop("nullable", False):
        spec["type"] = [spec["type"], "null"]
    if "properties" in spec:
        spec["properties"] = {key: local_schema(value) for key, value in spec["properties"].items()}
        spec["additionalProperties"] = False
    if "items" in spec:
        spec["items"] = local_schema(spec["items"])
    return spec


class LocalReviewModel(BaseLlm):
    port: int

    async def generate_content_async(self, llm_request, stream=False) -> AsyncGenerator[LlmResponse, None]:
        config = llm_request.config
        instruction = config.system_instruction or ""
        messages = [
            {"role": "system", "content": instruction},
            {"role": "user", "content": "Completa tu parte de la revisión con la evidencia facilitada."},
        ]
        payload = {
            "model": self.model, "messages": messages, "seed": 11310, "temperature": 0.1,
            "max_tokens": config.max_output_tokens or 2450,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        structured = config.response_mime_type == "application/json"
        if structured:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "grants_review", "strict": True, "schema": local_schema(config.response_schema)},
            }
        request = Request(f"{local_endpoint(self.port)}/chat/completions",
                          data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                          headers={"Content-Type": "application/json"})

        def completion():
            with urlopen(request, timeout=165) as response:
                return json.load(response)

        result = await asyncio.to_thread(completion)
        choice = result["choices"][0]
        message = choice["message"]["content"]
        truncated = choice["finish_reason"] == "length"
        if not isinstance(message, str) or not message.strip() or (structured and truncated):
            yield LlmResponse(error_code="LOCAL_OUTPUT", error_message="Salida local vacía o truncada.")
            return
        if truncated:
            message += "\n[Nota acotada por el límite de salida. Consulta el paquete para verificarla.]"
        usage = result["usage"]
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=message)]),
            model_version=result.get("model"),
            usage_metadata=types.GenerateContentResponseUsageMetadata(
                prompt_token_count=usage["prompt_tokens"], candidates_token_count=usage["completion_tokens"],
                total_token_count=usage["total_tokens"],
            ),
        )
