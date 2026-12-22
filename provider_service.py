"""Costruzione delle richieste ai provider e parsing delle risposte."""

import base64
import json
import re
import time
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen


runtime = None

def transcribe_audio(active_config, audio, mime_type):
    provider = active_config.get("provider")
    base_url = active_config.get("base_url") or ""
    api_key = active_config.get("api_key")
    configured_model = active_config.get("transcribe_model")
    model = (
        configured_model.strip()
        if isinstance(configured_model, str) and configured_model.strip()
        else runtime.TRANSCRIBE_MODELS.get(provider, "whisper-1")
    )
    stored_keys = active_config.get("api_keys")
    stored_keys = stored_keys if isinstance(stored_keys, dict) else {}
    candidates = []
    seen = set()
    if (
        (provider in runtime.TRANSCRIBE_ENDPOINTS or provider == "custom")
        and isinstance(api_key, str)
        and api_key
        and runtime.transcription_endpoint(provider, base_url)
    ):
        candidates.append((provider, api_key, model, base_url))
        seen.add(provider)
    for name in runtime.TRANSCRIBE_MODELS:
        if name in seen or name == "custom":
            continue
        key = stored_keys.get(name)
        if isinstance(key, str) and key:
            candidates.append((name, key, runtime.TRANSCRIBE_MODELS[name], ""))
            seen.add(name)
    if not candidates:
        if provider not in runtime.TRANSCRIBE_ENDPOINTS and provider != "custom":
            raise ValueError(
                "La trascrizione audio richiede OpenAI, Groq, Mistral, "
                "OpenRouter o un endpoint personalizzato compatibile."
            )
        raise ValueError("Configura una chiave API per trascrivere la voce.")
    for index, (name, key, candidate_model, candidate_base) in enumerate(candidates):
        request, endpoint = runtime._transcription_request(
            name, key, candidate_model, audio, mime_type, candidate_base,
        )
        try:
            with runtime.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            details = runtime._read_http_body(error)
            try:
                error.close()
            except Exception:  # noqa: BLE001 - closing must never hide the error
                pass
            # A missing audio route means the endpoint cannot transcribe at
            # all, so another saved provider is tried before giving up.
            if error.code in {404, 405} and index + 1 < len(candidates):
                continue
            location = urlsplit(endpoint)
            suffix = (
                f" (HTTP {error.code} su {location.netloc}{location.path})"
                if getattr(error, "code", None)
                else ""
            )
            if details:
                suffix = f"{suffix} {details[:200]}"
            raise ValueError(
                f"Il provider ha rifiutato la trascrizione{suffix}."
            ) from None
        except (TimeoutError, OSError):
            raise ValueError(
                "Il servizio di trascrizione non ha risposto in tempo. Riprova."
            ) from None
        text = payload.get("text") if isinstance(payload, dict) else None
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Il provider non ha restituito una trascrizione.")
        return text.strip()
    raise ValueError("Il provider ha rifiutato la trascrizione.")


def build_provider_request(
    provider, model, api_key, messages, system_prompt=None, enable_tools=False,
    enable_app_tools=False, base_url=None, merge_system_prompt=False,
    stream=False, extra_tools=None, exclude_tools=None, reasoning_effort=None,
):
    tool_definitions = []
    excluded = set(exclude_tools or ())
    if enable_tools:
        tool_definitions.append(runtime.TERMINAL_TOOL)
    if enable_app_tools:
        tool_definitions.extend(
            tool for tool in getattr(
                runtime, "ALL_APP_TOOLS", runtime.APP_TOOLS,
            ) if tool["name"] not in excluded
        )
    if extra_tools:
        tool_definitions.extend(extra_tools)
    headers = {"Content-Type": "application/json"}
    tool_messages = []
    for message in messages:
        if message["role"] == "system":
            continue
        if message["role"] == "user" and message.get("attachments"):
            tool_messages.append(runtime._provider_user_message(provider, message))
            continue
        if provider == "anthropic" and message["role"] == "tool":
            tool_result = {
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": message["tool_call_id"],
                    "content": message["content"],
                }],
            }
            if (
                tool_messages
                and tool_messages[-1]["role"] == "user"
                and isinstance(tool_messages[-1]["content"], list)
                and all(
                    block.get("type") == "tool_result"
                    for block in tool_messages[-1]["content"]
                )
            ):
                tool_messages[-1]["content"].extend(tool_result["content"])
            else:
                tool_messages.append(tool_result)
        elif provider == "google" and message["role"] == "tool":
            tool_result = {
                "role": "user",
                "parts": [{
                    "functionResponse": {
                        "name": message["name"],
                        "response": {"result": message["content"]},
                    },
                }],
            }
            if (
                tool_messages
                and tool_messages[-1]["role"] == "user"
                and all(
                    "functionResponse" in part
                    for part in tool_messages[-1]["parts"]
                )
            ):
                tool_messages[-1]["parts"].extend(tool_result["parts"])
            else:
                tool_messages.append(tool_result)
        elif provider == "google" and message.get("tool_calls"):
            parts = []
            if message.get("content"):
                parts.append({"text": message["content"]})
            for tool_call in message["tool_calls"]:
                parts.append({
                    "functionCall": {
                        "name": tool_call["function"]["name"],
                        "args": json.loads(tool_call["function"]["arguments"]),
                    },
                })
            tool_messages.append({"role": "model", "parts": parts})
        elif provider == "anthropic" and message.get("tool_calls"):
            content = []
            if message.get("content"):
                content.append({"type": "text", "text": message["content"]})
            for tool_call in message["tool_calls"]:
                content.append({
                    "type": "tool_use",
                    "id": tool_call["id"],
                    "name": tool_call["function"]["name"],
                    "input": json.loads(tool_call["function"]["arguments"]),
                })
            tool_messages.append({"role": "assistant", "content": content})
        elif provider == "google":
            role = "model" if message["role"] == "assistant" else "user"
            tool_messages.append({
                "role": role,
                "parts": [{"text": message.get("content") or ""}],
            })
        else:
            tool_messages.append(runtime._clean_provider_message(message))

    if provider == "openai":
        url = "https://api.openai.com/v1/chat/completions"
        headers["Authorization"] = f"Bearer {api_key}"
        openai_messages = []
        if merge_system_prompt:
            openai_messages = runtime.merge_instructions_into_messages(
                tool_messages, system_prompt or ""
            )
        else:
            openai_messages = [
                message for message in messages if message["role"] == "system"
            ] + tool_messages
            if system_prompt:
                openai_messages.insert(
                    0, {"role": "system", "content": system_prompt}
                )
        payload = {"model": model, "messages": openai_messages}
        if stream:
            payload["stream"] = True
        if tool_definitions:
            payload["tools"] = [
                {"type": "function", "function": tool}
                for tool in tool_definitions
            ]
            payload["tool_choice"] = "auto"
    elif provider == "anthropic":
        url = "https://api.anthropic.com/v1/messages"
        headers["x-api-key"] = api_key
        headers["anthropic-version"] = "2023-06-01"
        system = "\n".join(
            message["content"] for message in messages
            if message["role"] == "system"
        )
        if system_prompt:
            system = f"{system}\n\n{system_prompt}".strip()
        payload = {
            "model": model,
            "max_tokens": 2048,
            "messages": tool_messages,
        }
        if stream:
            payload["stream"] = True
        if system:
            payload["system"] = system
        if tool_definitions:
            payload["tools"] = [{
                "name": tool["name"],
                "description": tool["description"],
                "input_schema": tool["parameters"],
            } for tool in tool_definitions]
    elif provider == "google":
        action = "streamGenerateContent?alt=sse" if stream else "generateContent"
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{quote(model, safe='')}:{action}"
        )
        headers["x-goog-api-key"] = api_key
        payload = {"contents": tool_messages}
        system = "\n".join(
            message["content"] for message in messages
            if message["role"] == "system"
        )
        if system_prompt:
            system = f"{system}\n\n{system_prompt}".strip()
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        if tool_definitions:
            declarations = []
            for tool in tool_definitions:
                declarations.append({
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {
                            name: runtime.google_schema_value(property_schema)
                            for name, property_schema in tool["parameters"][
                                "properties"
                            ].items()
                        },
                        "required": tool["parameters"].get("required", []),
                    },
                })
            payload["tools"] = [{
                "functionDeclarations": [{
                    **declaration,
                } for declaration in declarations],
            }]
    elif provider == "openrouter":
        url = "https://openrouter.ai/api/v1/chat/completions"
        headers["Authorization"] = f"Bearer {api_key}"
        headers["HTTP-Referer"] = f"http://127.0.0.1:{runtime.PORT}"
        headers["X-OpenRouter-Title"] = "Assistente AI locale"
        openrouter_messages = []
        if merge_system_prompt:
            openrouter_messages = runtime.merge_instructions_into_messages(
                tool_messages, system_prompt or ""
            )
        else:
            openrouter_messages = [
                message for message in messages if message["role"] == "system"
            ] + tool_messages
            if system_prompt:
                openrouter_messages.insert(
                    0, {"role": "system", "content": system_prompt}
                )
        payload = {
            "model": runtime.OPENROUTER_FREE_MODEL,
            "messages": openrouter_messages,
        }
        if stream:
            payload["stream"] = True
        if tool_definitions:
            payload["tools"] = [
                {"type": "function", "function": tool}
                for tool in tool_definitions
            ]
            payload["tool_choice"] = "auto"
    elif provider in runtime.OPENAI_COMPATIBLE_PROVIDERS:
        url = (
            runtime.custom_chat_endpoint(base_url) if provider == "custom"
            else runtime.OPENAI_COMPATIBLE_ENDPOINTS[provider]
        )
        if provider not in runtime.API_KEY_OPTIONAL_PROVIDERS:
            headers["Authorization"] = f"Bearer {api_key}"
        if merge_system_prompt:
            compatible_messages = runtime.merge_instructions_into_messages(
                tool_messages, system_prompt or ""
            )
        else:
            compatible_messages = [
                message for message in messages if message["role"] == "system"
            ] + tool_messages
            if system_prompt:
                compatible_messages.insert(
                    0, {"role": "system", "content": system_prompt}
                )
        payload = {"model": model, "messages": compatible_messages}
        if reasoning_effort:
            payload["reasoning_effort"] = reasoning_effort
        if stream:
            payload["stream"] = True
        if tool_definitions:
            payload["tools"] = [
                {"type": "function", "function": tool}
                for tool in tool_definitions
            ]
            payload["tool_choice"] = "auto"
    else:
        raise ValueError("Provider non supportato.")

    return Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )


def _provider_error_message(payload):
    if not isinstance(payload, dict):
        return "Risposta del provider non valida."
    if "error" not in payload:
        return None
    message = payload["error"]
    if isinstance(message, dict):
        message = message.get("message") or str(message)
    return str(message)


def _parse_google_stream(response, job_id):
    content_parts = []
    calls = []
    json_lines = []
    json_mode = None
    for raw_line in response:
        if runtime._job_cancelled(job_id):
            return None
        line = raw_line.decode("utf-8", errors="replace") if isinstance(raw_line, bytes) else str(raw_line)
        line = line.strip()
        if json_mode is None:
            if not line:
                continue
            json_mode = line.startswith("{")
        if json_mode:
            json_lines.append(line)
            continue
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if not data or data == "[DONE]":
            continue
        try:
            event = json.loads(data)
        except json.JSONDecodeError:
            continue
        error = runtime._provider_error_message(event)
        if error:
            raise ValueError(error)
        for candidate in event.get("candidates") or []:
            for part in (candidate.get("content") or {}).get("parts") or []:
                text = part.get("text")
                if isinstance(text, str) and text:
                    content_parts.append(text)
                    runtime._set_job_partial(job_id, "".join(content_parts))
                call = part.get("functionCall")
                if isinstance(call, dict) and call.get("name"):
                    calls.append({
                        "id": uuid.uuid4().hex,
                        "name": call["name"],
                        "arguments": call.get("args") or {},
                    })
    if json_mode:
        try:
            payload = json.loads("\n".join(json_lines))
        except json.JSONDecodeError:
            raise ValueError("Risposta del provider non valida.") from None
        return runtime.parse_tool_response("google", payload)
    assistant = {"role": "assistant", "content": "".join(content_parts)}
    if calls:
        assistant["tool_calls"] = [{
            "id": call["id"],
            "type": "function",
            "function": {
                "name": call["name"],
                "arguments": json.dumps(call["arguments"]),
            },
        } for call in calls]
    return assistant, calls


def _parse_anthropic_stream(response, job_id):
    content_parts = []
    blocks = {}
    json_lines = []
    json_mode = None
    for raw_line in response:
        if runtime._job_cancelled(job_id):
            return None
        line = raw_line.decode("utf-8", errors="replace") if isinstance(raw_line, bytes) else str(raw_line)
        line = line.strip()
        if json_mode is None:
            if not line:
                continue
            json_mode = line.startswith("{")
        if json_mode:
            json_lines.append(line)
            continue
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if not data or data == "[DONE]":
            continue
        try:
            event = json.loads(data)
        except json.JSONDecodeError:
            continue
        error = runtime._provider_error_message(event)
        if error:
            raise ValueError(error)
        kind = event.get("type")
        index = event.get("index", 0)
        if kind == "content_block_start":
            block = event.get("content_block") or {}
            if block.get("type") == "tool_use":
                blocks[index] = {
                    "id": block.get("id") or uuid.uuid4().hex,
                    "name": block.get("name") or "",
                    "json": "",
                }
        elif kind == "content_block_delta":
            delta = event.get("delta") or {}
            if delta.get("type") == "text_delta" and delta.get("text"):
                content_parts.append(str(delta["text"]))
                runtime._set_job_partial(job_id, "".join(content_parts))
            elif delta.get("type") == "input_json_delta":
                entry = blocks.setdefault(
                    index, {"id": uuid.uuid4().hex, "name": "", "json": ""}
                )
                entry["json"] += str(delta.get("partial_json") or "")
    if json_mode:
        try:
            payload = json.loads("\n".join(json_lines))
        except json.JSONDecodeError:
            raise ValueError("Risposta del provider non valida.") from None
        return runtime.parse_tool_response("anthropic", payload)
    calls = []
    for index in sorted(blocks):
        entry = blocks[index]
        if not entry["name"]:
            continue
        try:
            arguments = json.loads(entry["json"] or "{}")
        except json.JSONDecodeError:
            raise ValueError("Argomenti dello strumento non validi.") from None
        calls.append({"id": entry["id"], "name": entry["name"], "arguments": arguments})
    assistant = {"role": "assistant", "content": "".join(content_parts)}
    if calls:
        assistant["tool_calls"] = [{
            "id": call["id"],
            "type": "function",
            "function": {
                "name": call["name"],
                "arguments": json.dumps(call["arguments"]),
            },
        } for call in calls]
    return assistant, calls


def parse_stream_response(provider, response, job_id):
    """Read an OpenAI-compatible SSE stream and expose partial text.

    Some compatible gateways ignore ``stream`` and answer with a normal JSON
    object. In that case the response is handed to ``parse_tool_response`` so
    the request still completes with the full reply.

    Returns the same ``(assistant_message, tool_calls)`` pair as
    ``parse_tool_response``, or ``None`` when the job was cancelled.
    """
    if provider == "google":
        return runtime._parse_google_stream(response, job_id)
    if provider == "anthropic":
        return runtime._parse_anthropic_stream(response, job_id)
    if provider not in runtime.OPENAI_COMPATIBLE_PROVIDERS:
        raise ValueError("Streaming non supportato per questo provider.")
    if runtime._job_cancelled(job_id):
        return None

    def json_result(payload):
        error = runtime._provider_error_message(payload)
        if error:
            raise ValueError(error)
        return runtime.parse_tool_response(provider, payload)

    if not hasattr(response, "__iter__"):
        body = response.read()
        if isinstance(body, bytes):
            body = body.decode("utf-8", errors="replace")
        try:
            return json_result(json.loads(body))
        except json.JSONDecodeError:
            raise ValueError("Risposta del provider non valida.") from None

    content_parts = []
    pending_calls = {}
    json_lines = []
    json_mode = None
    for raw_line in response:
        if runtime._job_cancelled(job_id):
            return None
        if isinstance(raw_line, bytes):
            line = raw_line.decode("utf-8", errors="replace")
        else:
            line = str(raw_line)
        line = line.strip()
        if json_mode is None:
            if not line:
                continue
            json_mode = line.startswith("{")
        if json_mode:
            json_lines.append(line)
            continue
        if not line or line.startswith(":") or line.startswith("event:"):
            continue
        if line.startswith("data:"):
            data = line[len("data:"):].strip()
        else:
            data = line
        if not data or data == "[DONE]":
            continue
        try:
            event = json.loads(data)
        except json.JSONDecodeError:
            continue
        error = runtime._provider_error_message(event)
        if error:
            raise ValueError(error)
        choices = event.get("choices") or []
        if not choices:
            continue
        choice = choices[0] if isinstance(choices[0], dict) else {}
        delta = choice.get("delta") or {}
        text = delta.get("content")
        if isinstance(text, str) and text:
            content_parts.append(text)
            runtime._set_job_partial(job_id, "".join(content_parts))
        for call in delta.get("tool_calls") or []:
            if not isinstance(call, dict):
                continue
            index = call.get("index")
            if not isinstance(index, int):
                index = 0
            entry = pending_calls.setdefault(
                index,
                {"id": "", "name": "", "arguments": ""},
            )
            if call.get("id"):
                entry["id"] = str(call["id"])
            function = call.get("function") or {}
            if function.get("name"):
                entry["name"] = str(function["name"])
            if function.get("arguments"):
                entry["arguments"] += str(function["arguments"])
    if json_mode:
        try:
            return json_result(json.loads("\n".join(json_lines)))
        except json.JSONDecodeError:
            raise ValueError("Risposta del provider non valida.") from None
    normalized_calls = []
    raw_calls = []
    for index in sorted(pending_calls):
        entry = pending_calls[index]
        if not entry["name"]:
            continue
        try:
            arguments = json.loads(entry["arguments"] or "{}")
        except json.JSONDecodeError:
            raise ValueError("Argomenti dello strumento non validi.") from None
        if not isinstance(arguments, dict):
            raise ValueError("Argomenti dello strumento non validi.")
        call_id = entry["id"] or uuid.uuid4().hex
        normalized_calls.append({
            "id": call_id,
            "name": entry["name"],
            "arguments": arguments,
        })
        raw_calls.append({
            "id": call_id,
            "type": "function",
            "function": {
                "name": entry["name"],
                "arguments": json.dumps(arguments),
            },
        })
    assistant_message = {
        "role": "assistant",
        "content": "".join(content_parts),
    }
    if raw_calls:
        assistant_message["tool_calls"] = raw_calls
    return assistant_message, normalized_calls


def parse_tool_response(provider, response):
    if provider in runtime.OPENAI_COMPATIBLE_PROVIDERS:
        message = response["choices"][0]["message"]
        tool_calls = message.get("tool_calls", [])
        normalized_calls = []
        for call in tool_calls:
            arguments = json.loads(call["function"]["arguments"])
            if not isinstance(arguments, dict):
                raise ValueError("Argomenti dello strumento non validi.")
            normalized_calls.append({
                "id": call["id"],
                "name": call["function"]["name"],
                "arguments": arguments,
            })
        assistant_message = {
            "role": "assistant",
            "content": message.get("content") or "",
        }
        usage = runtime.normalize_usage(provider, response)
        if usage:
            assistant_message["_usage"] = usage
        if tool_calls:
            assistant_message["tool_calls"] = tool_calls
        return assistant_message, normalized_calls

    if provider == "anthropic":
        blocks = response["content"]
        text = "\n".join(
            block["text"] for block in blocks if block.get("type") == "text"
        )
        normalized_calls = [
            {
                "id": block["id"],
                "name": block["name"],
                "arguments": block.get("input", {}),
            }
            for block in blocks if block.get("type") == "tool_use"
        ]
        if any(not isinstance(call["arguments"], dict) for call in normalized_calls):
            raise ValueError("Argomenti dello strumento non validi.")
        assistant_message = {"role": "assistant", "content": text}
        usage = runtime.normalize_usage(provider, response)
        if usage:
            assistant_message["_usage"] = usage
        if normalized_calls:
            assistant_message["tool_calls"] = [
                {
                    "id": call["id"],
                    "type": "function",
                    "function": {
                        "name": call["name"],
                        "arguments": json.dumps(call["arguments"]),
                    },
                }
                for call in normalized_calls
            ]
        return assistant_message, normalized_calls

    if provider == "google":
        parts = response["candidates"][0]["content"]["parts"]
        text = "\n".join(part["text"] for part in parts if "text" in part)
        normalized_calls = [
            {
                "id": uuid.uuid4().hex,
                "name": part["functionCall"]["name"],
                "arguments": part["functionCall"].get("args", {}),
            }
            for part in parts if "functionCall" in part
        ]
        if any(not isinstance(call["arguments"], dict) for call in normalized_calls):
            raise ValueError("Argomenti dello strumento non validi.")
        assistant_message = {"role": "assistant", "content": text}
        usage = runtime.normalize_usage(provider, response)
        if usage:
            assistant_message["_usage"] = usage
        if normalized_calls:
            assistant_message["tool_calls"] = [
                {
                    "id": call["id"],
                    "type": "function",
                    "function": {
                        "name": call["name"],
                        "arguments": json.dumps(call["arguments"]),
                    },
                }
                for call in normalized_calls
            ]
        return assistant_message, normalized_calls

    raise ValueError("Provider non supportato.")


def _provider_models_url(provider, base_url=""):
    if provider == "custom":
        base = runtime.normalize_base_url(base_url)
        return f"{base}/models" if base else ""
    if provider == "openrouter":
        return "https://openrouter.ai/api/v1/models"
    if provider == "ollama":
        base = runtime.normalize_base_url(base_url) or "http://localhost:11434/v1"
        return base.replace("/v1", "") + "/api/tags"
    endpoint = runtime.OPENAI_COMPATIBLE_ENDPOINTS.get(provider)
    if endpoint:
        return endpoint.replace("/chat/completions", "/models")
    if provider == "google":
        return "https://generativelanguage.googleapis.com/v1beta/models"
    if provider == "anthropic":
        return "https://api.anthropic.com/v1/models"
    return ""


def probe_provider(provider, model, base_url=""):
    """Check reachability and list models without sending a paid completion."""
    if provider not in runtime.PROVIDERS:
        raise ValueError("Provider non supportato.")
    url = runtime._provider_models_url(provider, base_url)
    if not url:
        raise ValueError("Questo provider non espone un elenco modelli.")
    with runtime.config_lock:
        active = runtime.config.copy()
    api_key = (active.get("api_keys") or {}).get(provider, "")
    headers = {"Accept": "application/json", "User-Agent": "NOKK"}
    if provider == "anthropic":
        if not api_key:
            raise ValueError("Salva prima la chiave API di Anthropic.")
        headers["x-api-key"] = api_key
        headers["anthropic-version"] = "2023-06-01"
    elif provider == "google":
        if not api_key:
            raise ValueError("Salva prima la chiave API di Google.")
        url = f"{url}?key={api_key}"
    elif provider not in runtime.API_KEY_OPTIONAL_PROVIDERS:
        if not api_key:
            raise ValueError("Salva prima la chiave API del provider.")
        headers["Authorization"] = f"Bearer {api_key}"
    request = Request(url, headers=headers, method="GET")
    try:
        with runtime.urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8") or "{}")
    except HTTPError as error:
        raise ValueError(
            f"Il provider ha risposto {error.code}: controlla chiave e indirizzo."
        ) from None
    except (URLError, OSError, ValueError) as error:
        raise ValueError(f"Connessione non riuscita: {error}") from None
    names = []
    if provider == "ollama":
        names = [item.get("name") for item in payload.get("models", []) if isinstance(item, dict)]
    else:
        for item in payload.get("data") or payload.get("models") or []:
            if not isinstance(item, dict):
                continue
            name = item.get("id") or item.get("name")
            if isinstance(name, str):
                names.append(name.split("/")[-1])
    names = [name for name in names if isinstance(name, str)][:200]
    if not names:
        return {
            "ok": True,
            "models": [],
            "message": "Connessione riuscita, ma il provider non ha restituito modelli.",
        }
    matched = any(model == name or name.startswith(model) or model.startswith(name)
                  for name in names)
    message = f"Connessione riuscita: {len(names)} modelli disponibili."
    if model and not matched:
        message += f" Il modello “{model}” non compare nell'elenco."
    return {"ok": True, "models": names, "message": message}


def list_ollama_models(base_url=""):
    base = runtime.normalize_base_url(base_url) or "http://localhost:11434/v1"
    url = base.replace("/v1", "") + "/api/tags"
    try:
        with runtime.urlopen(Request(url, headers={"User-Agent": "NOKK"}), timeout=4) as response:
            payload = json.loads(response.read().decode("utf-8") or "{}")
    except (HTTPError, URLError, OSError, ValueError):
        return []
    return [
        item["name"] for item in payload.get("models", [])
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    ][:200]
