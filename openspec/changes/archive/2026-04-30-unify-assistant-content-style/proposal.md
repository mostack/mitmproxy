## Why

In the AI Chat content view, assistant messages in **request bodies** (multi-turn conversations) are rendered as flat plain text, even when they contain structured blocks like thinking or tool_use. The same content types in **response bodies** render with rich UI — collapsible thinking blocks, formatted tool-use panels, and markdown support. This inconsistency makes it hard to read multi-turn request payloads that include assistant messages with thinking/tool-use.

## What Changes

- Update `_prettify_request` in the backend to emit the same section markers (`── Thinking ──`, `── Tool Use: <name> ──`) for structured content blocks within assistant messages, matching the format already used by `_prettify_anthropic_response` and `_prettify_stream`.
- The frontend parser (`parseAiChatContent`) already recognizes these markers — no frontend changes needed.

## Capabilities

### New Capabilities

- `structured-request-content`: Render structured content blocks (thinking, tool_use) in request-body assistant messages using the same section markers as responses, enabling rich UI rendering.

### Modified Capabilities

## Impact

- **Backend**: `mitmproxy/contentviews/_view_ai_chat.py` — `_prettify_request` method and `_format_content` helper
- **Frontend**: No changes needed — `AiChatView.tsx` already parses `── Thinking ──` and `── Tool Use: ... ──` markers
