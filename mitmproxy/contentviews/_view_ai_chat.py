import json
import re
from typing import Any

from mitmproxy.contentviews._api import Contentview
from mitmproxy.contentviews._api import Metadata


# ── Detection helpers ──────────────────────────────────────────────────────


_OPENAI_MODEL_RE = re.compile(
    r"^(gpt|o[134]|chatgpt|ft:gpt|ft:davinci)", re.IGNORECASE
)
_ANTHROPIC_MODEL_RE = re.compile(r"^claude", re.IGNORECASE)


def _parse_json(data: bytes) -> dict | list | None:
    try:
        return json.loads(data)
    except (ValueError, TypeError):
        return None


def _is_openai_request(obj: dict) -> bool:
    if "messages" not in obj or not isinstance(obj["messages"], list):
        return False
    if "model" not in obj:
        return False
    model = obj["model"]
    if isinstance(model, str) and _OPENAI_MODEL_RE.match(model):
        return True
    return False


def _is_openai_request_with_path(obj: dict, metadata: Metadata) -> bool:
    if (
        "messages" in obj
        and isinstance(obj["messages"], list)
        and "model" in obj
    ):
        if metadata.http_message is not None:
            msg = metadata.http_message
            path = getattr(msg, "path", "")
            if "/chat/completions" in path:
                return True
    return False


def _is_anthropic_request(obj: dict) -> bool:
    if "messages" not in obj or not isinstance(obj["messages"], list):
        return False
    has_top_level_system = "system" in obj and "messages" in obj
    model = obj.get("model", "")
    if isinstance(model, str) and _ANTHROPIC_MODEL_RE.match(model):
        return True
    if has_top_level_system:
        return True
    return False


def _is_openai_response(obj: dict) -> bool:
    if "choices" not in obj or not isinstance(obj["choices"], list):
        return False
    if not obj["choices"]:
        return False
    choice = obj["choices"][0]
    return "message" in choice or "delta" in choice


def _is_anthropic_response(obj: dict) -> bool:
    if "content" in obj and isinstance(obj["content"], list):
        model = obj.get("model", "")
        if isinstance(model, str) and _ANTHROPIC_MODEL_RE.match(model):
            return True
        if obj.get("role") == "assistant" and obj["content"]:
            return True
    return False


def _is_openai_sse(data: bytes) -> bool:
    text = data.decode("utf-8", errors="replace")
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("data: ") and line != "data: [DONE]":
            payload = line[6:]
            try:
                obj = json.loads(payload)
                if "choices" in obj and isinstance(obj["choices"], list):
                    if obj["choices"] and "delta" in obj["choices"][0]:
                        return True
            except (ValueError, TypeError):
                continue
    return False


def _is_anthropic_sse(data: bytes) -> bool:
    text = data.decode("utf-8", errors="replace")
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("data: "):
            try:
                obj = json.loads(line[6:])
                if obj.get("type") in (
                    "content_block_delta",
                    "message_start",
                ):
                    return True
            except (ValueError, TypeError):
                continue
    return False


# ── Formatting helpers ─────────────────────────────────────────────────────


_ROLE_LABELS = {
    "system": "System",
    "user": "User",
    "assistant": "Assistant",
    "tool": "Tool",
    "function": "Function",
    "developer": "Developer",
}

_ROLE_ICONS = {
    "system": "\u2699",
    "user": "\U0001f464",
    "assistant": "\U0001f916",
    "tool": "\U0001f527",
    "function": "\u26a1",
    "developer": "\U0001f6e0",
}


def _role_label(role: str) -> str:
    return f"{_ROLE_ICONS.get(role, '\u2022')} [{_ROLE_LABELS.get(role, role)}]"


def _format_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict):
                ptype = part.get("type", "unknown")
                if ptype == "text":
                    parts.append(part.get("text", ""))
                elif ptype == "image_url":
                    url = part.get("image_url", {}).get("url", "")
                    if len(url) > 100:
                        url = url[:100] + "..."
                    parts.append(f"[Image URL] {url}")
                elif ptype == "image":
                    source = part.get("source", {})
                    media_type = source.get("media_type", "unknown")
                    parts.append(f"[Image: {media_type}]")
                elif ptype == "tool_use":
                    name = part.get("name", "unknown")
                    inp = part.get("input", {})
                    parts.append(
                        f"[Tool Use: {name}]\n"
                        f"{json.dumps(inp, indent=2, ensure_ascii=False)}"
                    )
                elif ptype == "tool_result":
                    tool_id = part.get("tool_use_id", "")
                    content_val = part.get("content", "")
                    parts.append(
                        f"[Tool Result: {tool_id}]\n{content_val}"
                    )
                else:
                    parts.append(
                        f"[{ptype}] "
                        f"{json.dumps(part, indent=2, ensure_ascii=False)}"
                    )
            else:
                parts.append(str(part))
        return "\n".join(parts)
    if content is None:
        return "(null)"
    return str(content)


def _format_structured_content(content: list) -> str:
    lines: list[str] = []
    for part in content:
        if not isinstance(part, dict):
            lines.append(str(part))
            continue
        ptype = part.get("type", "")
        if ptype == "thinking":
            thinking_text = part.get("thinking", "")
            if thinking_text:
                lines.append("── Thinking ──")
                lines.append(thinking_text)
                lines.append(_divider())
        elif ptype == "text":
            lines.append(part.get("text", ""))
        elif ptype == "tool_use":
            name = part.get("name", "unknown")
            inp = part.get("input", {})
            lines.append(f"── Tool Use: {name} ──")
            lines.append(json.dumps(inp, indent=2, ensure_ascii=False))
            lines.append(_divider())
        elif ptype == "tool_result":
            tool_id = part.get("tool_use_id", "")
            content_val = part.get("content", "")
            lines.append(f"── Tool Result: {tool_id} ──")
            lines.append(str(content_val))
            lines.append(_divider())
        elif ptype == "image_url":
            url = part.get("image_url", {}).get("url", "")
            if len(url) > 100:
                url = url[:100] + "..."
            lines.append(f"[Image URL] {url}")
        elif ptype == "image":
            source = part.get("source", {})
            media_type = source.get("media_type", "unknown")
            lines.append(f"[Image: {media_type}]")
        else:
            lines.append(
                f"[{ptype}] "
                f"{json.dumps(part, indent=2, ensure_ascii=False)}"
            )
    return "\n".join(lines)


def _format_openai_tool_calls(tool_calls: list) -> list[str]:
    lines: list[str] = []
    for tc in tool_calls:
        if not isinstance(tc, dict):
            continue
        func = tc.get("function", {})
        name = func.get("name", "unknown")
        args = func.get("arguments", "{}")
        lines.append(f"── Tool Use: {name} ──")
        try:
            parsed = json.loads(args)
            lines.append(json.dumps(parsed, indent=2, ensure_ascii=False))
        except (ValueError, TypeError):
            lines.append(args)
        lines.append(_divider())
    return lines


def _format_usage_openai(usage: dict) -> str:
    parts = []
    if "prompt_tokens" in usage:
        parts.append(f"Prompt: {usage['prompt_tokens']}")
    if "completion_tokens" in usage:
        parts.append(f"Completion: {usage['completion_tokens']}")
    if "total_tokens" in usage:
        parts.append(f"Total: {usage['total_tokens']}")
    return " | ".join(parts) if parts else ""


def _format_usage_anthropic(usage: dict) -> str:
    parts = []
    if "input_tokens" in usage:
        parts.append(f"Input: {usage['input_tokens']}")
    if "output_tokens" in usage:
        parts.append(f"Output: {usage['output_tokens']}")
    if "cache_creation_input_tokens" in usage:
        parts.append(
            f"Cache Create: {usage['cache_creation_input_tokens']}"
        )
    if "cache_read_input_tokens" in usage:
        parts.append(f"Cache Read: {usage['cache_read_input_tokens']}")
    return " | ".join(parts) if parts else ""


def _divider() -> str:
    return "\u2500" * 60


# ── SSE Parsing ────────────────────────────────────────────────────────────


class _OpenAIToolCall:
    __slots__ = ("name", "id", "arguments_parts")

    def __init__(self) -> None:
        self.name = ""
        self.id = ""
        self.arguments_parts: list[str] = []

    @property
    def arguments(self) -> str:
        return "".join(self.arguments_parts)


def _parse_openai_stream(
    data: bytes,
) -> tuple[str, str, dict[int, _OpenAIToolCall], str]:
    text = data.decode("utf-8", errors="replace")
    content_parts: list[str] = []
    model = ""
    tool_calls: dict[int, _OpenAIToolCall] = {}
    finish_reason = ""
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("data: ") and line != "data: [DONE]":
            try:
                obj = json.loads(line[6:])
                if not model and "model" in obj:
                    model = obj["model"]
                for choice in obj.get("choices", []):
                    delta = choice.get("delta", {})
                    if "content" in delta and delta["content"]:
                        content_parts.append(delta["content"])
                    # Tool calls in streaming
                    for tc_delta in delta.get("tool_calls", []):
                        idx = tc_delta.get("index", 0)
                        if idx not in tool_calls:
                            tool_calls[idx] = _OpenAIToolCall()
                        tc = tool_calls[idx]
                        tc.id = tc_delta.get("id", tc.id)
                        func = tc_delta.get("function", {})
                        if "name" in func:
                            tc.name = func["name"]
                        if "arguments" in func:
                            tc.arguments_parts.append(func["arguments"])
                    # finish_reason
                    fr = choice.get("finish_reason", "")
                    if fr:
                        finish_reason = fr
            except (ValueError, TypeError):
                continue
    return "".join(content_parts), model, tool_calls, finish_reason


class _StreamBlock:
    __slots__ = ("btype", "text", "tool_name", "tool_id", "json_parts")

    def __init__(self, btype: str) -> None:
        self.btype = btype
        self.text = ""
        self.tool_name = ""
        self.tool_id = ""
        self.json_parts: list[str] = []

    @property
    def json_input(self) -> str:
        return "".join(self.json_parts)


def _parse_anthropic_stream(
    data: bytes,
) -> tuple[list[_StreamBlock], str, dict]:
    text = data.decode("utf-8", errors="replace")
    blocks: dict[int, _StreamBlock] = {}
    model = ""
    usage: dict = {}
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("data: "):
            try:
                obj = json.loads(line[6:])
                event_type = obj.get("type", "")
                if event_type == "message_start":
                    msg = obj.get("message", {})
                    model = msg.get("model", model)
                    usage = msg.get("usage", usage)
                elif event_type == "content_block_start":
                    idx = obj.get("index", 0)
                    cb = obj.get("content_block", {})
                    btype = cb.get("type", "text")
                    block = _StreamBlock(btype)
                    if btype == "tool_use":
                        block.tool_name = cb.get("name", "unknown")
                        block.tool_id = cb.get("id", "")
                    elif btype == "thinking":
                        block.text = cb.get("thinking", "")
                    blocks[idx] = block
                elif event_type == "content_block_delta":
                    delta = obj.get("delta", {})
                    idx = obj.get("index", 0)
                    block = blocks.get(idx)
                    if block is None:
                        block = _StreamBlock("text")
                        blocks[idx] = block
                    dtype = delta.get("type", "")
                    if dtype == "text_delta":
                        text_val = delta.get("text", "")
                        if text_val:
                            block.text += text_val
                    elif dtype == "thinking_delta":
                        thinking_val = delta.get("thinking", "")
                        if thinking_val:
                            block.text += thinking_val
                    elif dtype == "input_json_delta":
                        json_val = delta.get("partial_json", "")
                        if json_val:
                            block.json_parts.append(json_val)
                elif event_type == "message_delta":
                    delta_usage = obj.get("usage", {})
                    usage.update(delta_usage)
            except (ValueError, TypeError):
                continue
    ordered = [blocks[i] for i in sorted(blocks)]
    return ordered, model, usage


# ── Contentview ────────────────────────────────────────────────────────────


class AiChatContentview(Contentview):
    name = "AI Chat"

    def prettify(self, data: bytes, metadata: Metadata) -> str:
        obj = _parse_json(data)
        if obj is not None and isinstance(obj, dict):
            from mitmproxy.http import Request, Response

            if metadata.http_message is not None:
                if isinstance(metadata.http_message, Request):
                    return self._prettify_request(obj)
                elif isinstance(metadata.http_message, Response):
                    return self._prettify_response(obj, data, metadata)

            if _is_openai_response(obj) or _is_anthropic_response(obj):
                return self._prettify_response(obj, data, metadata)
            if _is_openai_request(obj) or _is_anthropic_request(obj):
                return self._prettify_request(obj)

        # Try SSE stream
        if (
            metadata.content_type
            and "text/event-stream" in metadata.content_type
        ) or b"data:" in data[:200]:
            return self._prettify_stream(data, metadata)

        raise ValueError("Not an AI chat message.")

    def _prettify_request(self, obj: dict) -> str:
        lines: list[str] = []
        provider = (
            "OpenAI" if _is_openai_request(obj) else "Anthropic"
        )
        model = obj.get("model", "unknown")
        lines.append(f"Provider: {provider}")
        lines.append(f"Model: {model}")

        params = []
        for key in (
            "temperature",
            "max_tokens",
            "top_p",
            "stream",
            "max_tokens_to_sample",
        ):
            if key in obj:
                params.append(f"{key}={obj[key]}")
        if params:
            lines.append(f"Parameters: {', '.join(params)}")
        lines.append(_divider())

        if "system" in obj and provider == "Anthropic":
            system = obj["system"]
            if isinstance(system, str):
                lines.append(_role_label("system"))
                lines.append(system)
                lines.append(_divider())
            elif isinstance(system, list):
                for block in system:
                    if (
                        isinstance(block, dict)
                        and block.get("type") == "text"
                    ):
                        lines.append(_role_label("system"))
                        lines.append(block.get("text", ""))
                        lines.append(_divider())

        for msg in obj.get("messages", []):
            if not isinstance(msg, dict):
                continue
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            lines.append(_role_label(role))
            # Include tool_call_id context for tool result messages
            if role == "tool":
                tool_call_id = msg.get("tool_call_id", "")
                if tool_call_id:
                    lines.append(f"(tool_call_id: {tool_call_id})")
            if isinstance(content, list) and content and isinstance(content[0], dict):
                lines.append(_format_structured_content(content))
            else:
                lines.append(_format_content(content))
            lines.append(_divider())

        return "\n".join(lines)

    def _prettify_response(
        self, obj: dict, data: bytes, metadata: Metadata
    ) -> str:
        if _is_openai_response(obj):
            return self._prettify_openai_response(obj)
        elif _is_anthropic_response(obj):
            return self._prettify_anthropic_response(obj)
        raise ValueError("Not an AI chat response.")

    def _prettify_openai_response(self, obj: dict) -> str:
        lines: list[str] = []
        model = obj.get("model", "unknown")
        usage = obj.get("usage", {})

        lines.append("Provider: OpenAI")
        lines.append(f"Model: {model}")
        if usage:
            lines.append(f"Tokens: {_format_usage_openai(usage)}")

        # Collect finish_reason from first choice for metadata
        first_finish = ""
        if obj.get("choices"):
            first_finish = obj["choices"][0].get("finish_reason", "")
        if first_finish:
            lines.append(f"Stop Reason: {first_finish}")

        lines.append(_divider())

        for choice in obj.get("choices", []):
            msg = choice.get("message", choice.get("delta", {}))
            role = msg.get("role", "assistant")
            content = msg.get("content", "")
            refusal = msg.get("refusal", "")
            tool_calls = msg.get("tool_calls")
            function_call = msg.get("function_call")

            lines.append(_role_label(role))
            if content:
                lines.append(_format_content(content))
            if refusal:
                lines.append(f"[Refusal] {refusal}")

            # Structured tool_calls
            if tool_calls and isinstance(tool_calls, list):
                lines.extend(_format_openai_tool_calls(tool_calls))

            # Legacy function_call
            if function_call and isinstance(function_call, dict):
                fc_name = function_call.get("name", "unknown")
                fc_args = function_call.get("arguments", "{}")
                lines.append(f"── Tool Use: {fc_name} ──")
                try:
                    parsed = json.loads(fc_args)
                    lines.append(
                        json.dumps(parsed, indent=2, ensure_ascii=False)
                    )
                except (ValueError, TypeError):
                    lines.append(fc_args)
                lines.append(_divider())

            lines.append(_divider())

        return "\n".join(lines)

    def _prettify_anthropic_response(self, obj: dict) -> str:
        lines: list[str] = []
        model = obj.get("model", "unknown")
        usage = obj.get("usage", {})

        lines.append("Provider: Anthropic")
        lines.append(f"Model: {model}")
        if usage:
            lines.append(f"Tokens: {_format_usage_anthropic(usage)}")
        stop_reason = obj.get("stop_reason", "")
        if stop_reason:
            lines.append(f"Stop Reason: {stop_reason}")
        lines.append(_divider())

        role = obj.get("role", "assistant")
        lines.append(_role_label(role))

        for block in obj.get("content", []):
            if not isinstance(block, dict):
                continue
            btype = block.get("type", "")
            if btype == "thinking":
                thinking_text = block.get("thinking", "")
                if thinking_text:
                    lines.append(f"── Thinking ──")
                    lines.append(thinking_text)
                    lines.append(_divider())
            elif btype == "text":
                lines.append(block.get("text", ""))
            elif btype == "tool_use":
                name = block.get("name", "unknown")
                inp = block.get("input", {})
                lines.append(f"── Tool Use: {name} ──")
                lines.append(
                    json.dumps(inp, indent=2, ensure_ascii=False)
                )
                lines.append(_divider())
            else:
                lines.append(
                    f"[{btype}] "
                    f"{json.dumps(block, indent=2, ensure_ascii=False)}"
                )
        lines.append(_divider())
        return "\n".join(lines)

    def _prettify_stream(self, data: bytes, metadata: Metadata) -> str:
        if _is_openai_sse(data):
            content, model, tool_calls, finish_reason = (
                _parse_openai_stream(data)
            )
            lines = [
                "Provider: OpenAI",
                f"Model: {model}",
            ]
            if finish_reason:
                lines.append(f"Stop Reason: {finish_reason}")
            lines.append("[Streamed]")
            lines.append(_divider())
            lines.append(_role_label("assistant"))
            if content:
                lines.append(content)
            for idx in sorted(tool_calls):
                tc = tool_calls[idx]
                lines.append(f"── Tool Use: {tc.name} ──")
                try:
                    parsed = json.loads(tc.arguments)
                    lines.append(
                        json.dumps(parsed, indent=2, ensure_ascii=False)
                    )
                except (ValueError, TypeError):
                    lines.append(tc.arguments)
                lines.append(_divider())
            lines.append(_divider())
            return "\n".join(lines)

        if _is_anthropic_sse(data):
            blocks, model, usage = _parse_anthropic_stream(data)
            lines: list[str] = [
                "Provider: Anthropic",
                f"Model: {model}",
            ]
            if usage:
                lines.append(
                    f"Tokens: {_format_usage_anthropic(usage)}"
                )
            lines += ["[Streamed]", _divider(), _role_label("assistant")]

            text_parts: list[str] = []
            for block in blocks:
                if block.btype == "thinking" and block.text:
                    text_parts.append("── Thinking ──")
                    text_parts.append(block.text)
                    text_parts.append(_divider())
                elif block.btype == "tool_use":
                    text_parts.append(
                        f"── Tool Use: {block.tool_name} ──"
                    )
                    text_parts.append(block.json_input)
                    text_parts.append(_divider())
                elif block.btype == "text" and block.text:
                    text_parts.append(block.text)

            if text_parts:
                lines.extend(text_parts)
            lines.append(_divider())
            return "\n".join(lines)

        raise ValueError("Not an AI chat streaming message.")

    def render_priority(self, data: bytes, metadata: Metadata) -> float:
        if not data:
            return 0

        ct = metadata.content_type or ""

        if "text/event-stream" in ct or b"data:" in data[:200]:
            if _is_openai_sse(data) or _is_anthropic_sse(data):
                return 3

        if "json" not in ct:
            return 0

        obj = _parse_json(data)
        if obj is None or not isinstance(obj, dict):
            return 0

        if _is_openai_request(obj):
            return 3
        if _is_anthropic_request(obj):
            return 3
        if _is_openai_response(obj):
            return 3
        if _is_anthropic_response(obj):
            return 3
        if _is_openai_request_with_path(obj, metadata):
            return 3

        return 0


ai_chat = AiChatContentview()
