import json
import re
from typing import Any

from mitmproxy.contentviews._api import Contentview
from mitmproxy.contentviews._api import Metadata


# ── Detection helpers ──────────────────────────────────────────────────────────


def _parse_json(data: bytes) -> dict | list | None:
    """Parse bytes as JSON, returning None on failure."""
    try:
        return json.loads(data)
    except (ValueError, TypeError):
        return None


_OPENAI_MODEL_RE = re.compile(
    r"^(gpt|o[134]|chatgpt|ft:gpt|ft:davinci)", re.IGNORECASE
)
_ANTHROPIC_MODEL_RE = re.compile(r"^claude", re.IGNORECASE)


def _is_openai_request(obj: dict) -> bool:
    """Detect OpenAI Chat Completions request by body structure."""
    if "messages" not in obj or not isinstance(obj["messages"], list):
        return False
    if "model" not in obj:
        return False
    model = obj["model"]
    if isinstance(model, str) and _OPENAI_MODEL_RE.match(model):
        return True
    # Fallback: check path if we have flow info — handled in render_priority
    return False


def _is_openai_request_with_path(obj: dict, metadata: Metadata) -> bool:
    """Fallback detection using URL path when model name is unfamiliar."""
    if "messages" in obj and isinstance(obj["messages"], list) and "model" in obj:
        if metadata.http_message is not None:
            msg = metadata.http_message
            path = getattr(msg, "path", "")
            if "/chat/completions" in path:
                return True
    return False


def _is_anthropic_request(obj: dict) -> bool:
    """Detect Anthropic Messages API request by body structure."""
    if "messages" not in obj or not isinstance(obj["messages"], list):
        return False
    # Anthropic has system as a top-level field, separate from messages
    has_top_level_system = "system" in obj and "messages" in obj
    model = obj.get("model", "")
    if isinstance(model, str) and _ANTHROPIC_MODEL_RE.match(model):
        return True
    # Check for Anthropic-specific structure: messages array without "system" role
    if has_top_level_system:
        return True
    return False


def _is_openai_response(obj: dict) -> bool:
    """Detect OpenAI Chat Completions response."""
    if "choices" not in obj or not isinstance(obj["choices"], list):
        return False
    if not obj["choices"]:
        return False
    choice = obj["choices"][0]
    return "message" in choice or "delta" in choice


def _is_anthropic_response(obj: dict) -> bool:
    """Detect Anthropic Messages API response."""
    if "content" in obj and isinstance(obj["content"], list):
        model = obj.get("model", "")
        if isinstance(model, str) and _ANTHROPIC_MODEL_RE.match(model):
            return True
        # Also check for role: assistant with content blocks
        if obj.get("role") == "assistant" and obj["content"]:
            return True
    return False


def _is_openai_sse(data: bytes) -> bool:
    """Detect OpenAI streaming SSE response."""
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
    """Detect Anthropic streaming SSE response."""
    text = data.decode("utf-8", errors="replace")
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("data: "):
            try:
                obj = json.loads(line[6:])
                if obj.get("type") == "content_block_delta":
                    return True
                if obj.get("type") == "message_start":
                    return True
            except (ValueError, TypeError):
                continue
    return False


# ── Formatting helpers ──────────────────────────────────────────────────────────

_ROLE_LABELS = {
    "system": "System",
    "user": "User",
    "assistant": "Assistant",
    "tool": "Tool",
    "function": "Function",
    "developer": "Developer",
}

_ROLE_ICONS = {
    "system": "⚙",
    "user": "👤",
    "assistant": "🤖",
    "tool": "🔧",
    "function": "⚡",
    "developer": "🛠",
}


def _role_label(role: str) -> str:
    return f"{_ROLE_ICONS.get(role, '•')} [{_ROLE_LABELS.get(role, role)}]"


def _format_content(content: Any) -> str:
    """Format a message's content, handling string and multimodal array formats."""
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
                    parts.append(f"[Tool Use: {name}]\n{json.dumps(inp, indent=2, ensure_ascii=False)}")
                elif ptype == "tool_result":
                    tool_use_id = part.get("tool_use_id", "")
                    content_val = part.get("content", "")
                    parts.append(f"[Tool Result: {tool_use_id}]\n{content_val}")
                else:
                    parts.append(f"[{ptype}] {json.dumps(part, indent=2, ensure_ascii=False)}")
            else:
                parts.append(str(part))
        return "\n".join(parts)
    if content is None:
        return "(null)"
    return str(content)


def _format_usage_openai(usage: dict) -> str:
    """Format OpenAI usage statistics."""
    parts = []
    if "prompt_tokens" in usage:
        parts.append(f"Prompt: {usage['prompt_tokens']}")
    if "completion_tokens" in usage:
        parts.append(f"Completion: {usage['completion_tokens']}")
    if "total_tokens" in usage:
        parts.append(f"Total: {usage['total_tokens']}")
    return " | ".join(parts) if parts else ""


def _format_usage_anthropic(usage: dict) -> str:
    """Format Anthropic usage statistics."""
    parts = []
    if "input_tokens" in usage:
        parts.append(f"Input: {usage['input_tokens']}")
    if "output_tokens" in usage:
        parts.append(f"Output: {usage['output_tokens']}")
    if "cache_creation_input_tokens" in usage:
        parts.append(f"Cache Create: {usage['cache_creation_input_tokens']}")
    if "cache_read_input_tokens" in usage:
        parts.append(f"Cache Read: {usage['cache_read_input_tokens']}")
    return " | ".join(parts) if parts else ""


def _divider(char: str = "─") -> str:
    return char * 60


# ── SSE Parsing ────────────────────────────────────────────────────────────────


def _parse_openai_stream(data: bytes) -> tuple[str, str]:
    """Parse OpenAI SSE stream, return (concatenated content, model name)."""
    text = data.decode("utf-8", errors="replace")
    content_parts = []
    model = ""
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
            except (ValueError, TypeError):
                continue
    return "".join(content_parts), model


def _parse_anthropic_stream(data: bytes) -> tuple[str, str, dict]:
    """Parse Anthropic SSE stream, return (content, model, usage)."""
    text = data.decode("utf-8", errors="replace")
    content_parts = []
    model = ""
    usage = {}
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
                elif event_type == "content_block_delta":
                    delta = obj.get("delta", {})
                    if delta.get("type") == "text_delta":
                        text_val = delta.get("text", "")
                        if text_val:
                            content_parts.append(text_val)
                elif event_type == "message_delta":
                    delta_usage = obj.get("usage", {})
                    usage.update(delta_usage)
                    delta = obj.get("delta", {})
                    # Some models may include stop_reason
            except (ValueError, TypeError):
                continue
    return "".join(content_parts), model, usage


# ── Main contentview ──────────────────────────────────────────────────────────


class AiChatContentview(Contentview):
    name = "AI Chat"

    def prettify(
        self,
        data: bytes,
        metadata: Metadata,
    ) -> str:
        obj = _parse_json(data)
        if obj is None:
            # Try SSE parsing
            ct = metadata.content_type or ""
            if "text/event-stream" in ct or b"data:" in data[:200]:
                return self._prettify_stream(data, metadata)
            raise ValueError("Not an AI chat message.")

        if isinstance(obj, dict):
            # Determine if request or response
            if metadata.http_message is not None:
                from mitmproxy.http import Request, Response

                if isinstance(metadata.http_message, Request):
                    return self._prettify_request(obj)
                elif isinstance(metadata.http_message, Response):
                    return self._prettify_response(obj, data, metadata)

            # Fallback heuristic
            if _is_openai_response(obj) or _is_anthropic_response(obj):
                return self._prettify_response(obj, data, metadata)
            if _is_openai_request(obj) or _is_anthropic_request(obj):
                return self._prettify_request(obj)

        raise ValueError("Not an AI chat message.")

    def _prettify_request(self, obj: dict) -> str:
        lines = []
        provider = "OpenAI" if _is_openai_request(obj) else "Anthropic"
        model = obj.get("model", "unknown")
        lines.append(f"Provider: {provider}")
        lines.append(f"Model: {model}")

        # Show key parameters
        params = []
        for key in ("temperature", "max_tokens", "top_p", "stream", "max_tokens_to_sample"):
            if key in obj:
                params.append(f"{key}={obj[key]}")
        if params:
            lines.append(f"Parameters: {', '.join(params)}")

        lines.append(_divider())

        # Anthropic: system is top-level
        if "system" in obj and provider == "Anthropic":
            system = obj["system"]
            if isinstance(system, str):
                lines.append(f"{_role_label('system')}")
                lines.append(system)
                lines.append(_divider())
            elif isinstance(system, list):
                for block in system:
                    if isinstance(block, dict) and block.get("type") == "text":
                        lines.append(f"{_role_label('system')}")
                        lines.append(block.get("text", ""))
                        lines.append(_divider())

        # Messages
        for msg in obj.get("messages", []):
            if not isinstance(msg, dict):
                continue
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            lines.append(f"{_role_label(role)}")
            lines.append(_format_content(content))
            lines.append(_divider())

        return "\n".join(lines)

    def _prettify_response(self, obj: dict, data: bytes, metadata: Metadata) -> str:
        lines = []

        if _is_openai_response(obj):
            return self._prettify_openai_response(obj)
        elif _is_anthropic_response(obj):
            return self._prettify_anthropic_response(obj)
        else:
            # Maybe it's a stream body that was JSON-parsable
            raise ValueError("Not an AI chat response.")

    def _prettify_openai_response(self, obj: dict) -> str:
        lines = []
        model = obj.get("model", "unknown")
        usage = obj.get("usage", {})

        lines.append(f"Provider: OpenAI")
        lines.append(f"Model: {model}")
        if usage:
            lines.append(f"Tokens: {_format_usage_openai(usage)}")
        lines.append(_divider())

        for choice in obj.get("choices", []):
            msg = choice.get("message", choice.get("delta", {}))
            role = msg.get("role", "assistant")
            content = msg.get("content", "")
            finish_reason = choice.get("finish_reason", "")
            lines.append(f"{_role_label(role)}")
            if content:
                lines.append(_format_content(content))
            if finish_reason:
                lines.append(f"(finish_reason: {finish_reason})")
            lines.append(_divider())

        return "\n".join(lines)

    def _prettify_anthropic_response(self, obj: dict) -> str:
        lines = []
        model = obj.get("model", "unknown")
        usage = obj.get("usage", {})

        lines.append(f"Provider: Anthropic")
        lines.append(f"Model: {model}")
        if usage:
            lines.append(f"Tokens: {_format_usage_anthropic(usage)}")
        stop_reason = obj.get("stop_reason", "")
        if stop_reason:
            lines.append(f"Stop Reason: {stop_reason}")
        lines.append(_divider())

        role = obj.get("role", "assistant")
        lines.append(f"{_role_label(role)}")

        for block in obj.get("content", []):
            if not isinstance(block, dict):
                continue
            btype = block.get("type", "")
            if btype == "text":
                lines.append(block.get("text", ""))
            elif btype == "tool_use":
                name = block.get("name", "unknown")
                inp = block.get("input", {})
                lines.append(f"[Tool Use: {name}]")
                lines.append(json.dumps(inp, indent=2, ensure_ascii=False))
            else:
                lines.append(f"[{btype}] {json.dumps(block, indent=2, ensure_ascii=False)}")

        lines.append(_divider())
        return "\n".join(lines)

    def _prettify_stream(self, data: bytes, metadata: Metadata) -> str:
        """Handle SSE streaming responses."""
        ct = metadata.content_type or ""

        if _is_openai_sse(data):
            content, model = _parse_openai_stream(data)
            lines = []
            lines.append("Provider: OpenAI")
            lines.append(f"Model: {model}")
            lines.append("[Streamed]")
            lines.append(_divider())
            lines.append(f"{_role_label('assistant')}")
            if content:
                lines.append(content)
            lines.append(_divider())
            return "\n".join(lines)

        if _is_anthropic_sse(data):
            content, model, usage = _parse_anthropic_stream(data)
            lines = []
            lines.append("Provider: Anthropic")
            lines.append(f"Model: {model}")
            if usage:
                lines.append(f"Tokens: {_format_usage_anthropic(usage)}")
            lines.append("[Streamed]")
            lines.append(_divider())
            lines.append(f"{_role_label('assistant')}")
            if content:
                lines.append(content)
            lines.append(_divider())
            return "\n".join(lines)

        raise ValueError("Not an AI chat streaming message.")

    def render_priority(
        self,
        data: bytes,
        metadata: Metadata,
    ) -> float:
        if not data:
            return 0

        ct = metadata.content_type or ""

        # Check SSE streams first
        if "text/event-stream" in ct or b"data:" in data[:200]:
            if _is_openai_sse(data) or _is_anthropic_sse(data):
                return 3

        # Must be JSON content type
        if "json" not in ct:
            return 0

        obj = _parse_json(data)
        if obj is None or not isinstance(obj, dict):
            return 0

        # Detection
        if _is_openai_request(obj):
            return 3
        if _is_anthropic_request(obj):
            return 3
        if _is_openai_response(obj):
            return 3
        if _is_anthropic_response(obj):
            return 3

        # Fallback: check path for OpenAI
        if _is_openai_request_with_path(obj, metadata):
            return 3

        return 0


ai_chat = AiChatContentview()
