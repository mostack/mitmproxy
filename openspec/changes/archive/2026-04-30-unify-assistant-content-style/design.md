## Context

The AI Chat content view has two formatting paths in the backend (`_view_ai_chat.py`):

- **`_prettify_response`** (and `_prettify_stream`) emits structured section markers like `── Thinking ──` and `── Tool Use: <name> ──` for content blocks within assistant messages. The frontend `parseAiChatContent` parser recognizes these markers and renders them as collapsible `ThinkingBlock` and `ToolUseBlock` components.

- **`_prettify_request`** calls `_format_content()` which flattens all content — including thinking and tool_use blocks — into plain text lines like `[Tool Use: name]` and `[Thinking]`. The frontend renders these as plain text because no section markers are present.

This means a multi-turn Anthropic request where the assistant previously used thinking or tool calls shows those blocks as flat text, while the equivalent response shows them with rich UI.

## Goals / Non-Goals

**Goals:**
- Make request-body assistant messages render thinking and tool_use blocks with the same rich UI as responses
- Keep the text format compatible with the existing frontend parser (no frontend changes needed)
- Preserve existing formatting for simple text content and non-assistant roles

**Non-Goals:**
- Changing how tool_result blocks are rendered (they remain as plain text for now)
- Modifying the frontend component or parser
- Changing the response formatting path

## Decisions

**1. Replace `_format_content` with structured section markers in `_prettify_request`**

When a message's content is a list of blocks (Anthropic-style), iterate each block and emit `── Thinking ──` / `── Tool Use: <name> ──` section markers — exactly matching the format from `_prettify_anthropic_response`. This makes the same frontend code path handle both request and response content.

**Alternative considered**: Add a new frontend parser for the `[Tool Use: ...]` / `[Thinking]` text format. Rejected because it duplicates logic and the section-marker format already works.

**2. Keep `_format_content` as a fallback for simple string content and non-structured payloads**

OpenAI request messages have `content` as a string, not a list of blocks. For these, `_format_content` still applies unchanged. Only when content is a list of dicts (Anthropic multi-block format) do we use the structured path.

**3. Handle tool_result blocks with a lightweight marker**

tool_result blocks in user messages will use `── Tool Result: <id> ──` markers so they also render distinctly, even though the frontend currently treats them as plain text. This is forward-compatible.

## Risks / Trade-offs

- **Frontend ignores tool_result markers** → Not a regression; tool_result content still displays as text. The marker just makes it visually distinct in raw text view.
- **OpenAI requests unaffected** → OpenAI request messages use string content, so they continue through `_format_content` unchanged. No risk of breaking existing behavior.
- **Divider placement** → Dividers between blocks within a single message could confuse the parser if not placed correctly. The response path already solved this: dividers close a section, and the parser skips dividers when collecting structured blocks.
