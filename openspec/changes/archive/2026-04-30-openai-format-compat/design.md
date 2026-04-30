## Context

The AI Chat contentview (`_view_ai_chat.py`) already detects both OpenAI and Anthropic API traffic and produces a unified plain-text format consumed by the React frontend (`AiChatView.tsx`). The Anthropic path fully renders structured content — thinking blocks and tool_use blocks with collapsible UI. The OpenAI path, however, only renders `message.content` as flat text and ignores `message.tool_calls` entirely. Streaming is similarly limited: Anthropic streams reassemble content blocks including tool_use, while OpenAI streams only concatenate `delta.content` fragments.

The frontend parser already understands `── Tool Use: <name> ──` and `── Thinking ──` section markers. The design goal is to make the Python backend produce these same markers for OpenAI tool_calls so the frontend works without structural changes.

## Goals / Non-Goals

**Goals:**
- Render OpenAI `message.tool_calls` as structured `── Tool Use: <name> ──` sections in non-streaming responses
- Reassemble OpenAI streaming `delta.tool_calls` fragments and render them as structured tool use blocks
- Display `finish_reason` and `refusal` fields as metadata badges
- Reuse the existing frontend parsing and rendering pipeline without changes

**Non-Goals:**
- OpenAI "reasoning tokens" / o1/o3 thinking content (not yet in standard API response shape)
- Modifying the frontend `AiChatView.tsx` parser (backend produces the same text format)
- Supporting OpenAI image tool outputs or non-function tool types
- Changing detection heuristics or priority scoring

## Decisions

### 1. Reuse Anthropic-style section markers for OpenAI tool_calls

**Decision**: Format OpenAI `tool_calls` using the same `── Tool Use: <name> ──` markers already produced for Anthropic.

**Rationale**: The frontend already parses these markers in `parseAiChatContent()`. No frontend changes needed. The text contract between Python and TypeScript stays unified.

**Alternative**: Add new `── Function Call: <name> ──` markers and teach the frontend a new section type. Rejected — adds complexity for no user-facing difference.

### 2. Reassemble streaming tool_call arguments by index

**Decision**: Track `delta.tool_calls` by their `index` field, accumulating `function.arguments` partial strings, then flush complete tool calls after stream ends.

**Rationale**: OpenAI streams tool calls as incremental fragments: each SSE chunk carries `delta.tool_calls[].function.arguments` as a partial JSON string. The `index` field identifies which tool call the fragment belongs to (multiple tool calls can stream simultaneously). This mirrors how `_parse_anthropic_stream()` uses `_StreamBlock` keyed by `content_block` index.

**Alternative**: Buffer raw stream and JSON-parse tool calls at the end. Rejected — same complexity but less incremental.

### 3. Extract finish_reason and refusal as metadata

**Decision**: Display `finish_reason` in the `Stop Reason:` metadata line and `refusal` as inline text in the message body.

**Rationale**: `finish_reason: "tool_calls"` is semantically equivalent to Anthropic's `stop_reason: "tool_use"` — both indicate the model stopped to invoke tools. Displaying it as `Stop Reason:` is consistent. `refusal` is rare but important to surface.

### 4. Use a lightweight `_OpenAIToolCall` dataclass for stream reassembly

**Decision**: Create a minimal class with `name`, `id`, and `arguments_parts: list[str]` fields, keyed by `index`.

**Rationale**: Cleaner than reusing `_StreamBlock` (which has `btype`, `text`, `json_parts` fields not aligned with OpenAI's structure). Keeps the two streaming parsers independent.

## Risks / Trade-offs

- **[Fragmented JSON in streaming tool_calls]** → The `function.arguments` field is streamed as partial JSON strings that may not be valid JSON until the full fragment is assembled. Mitigation: concatenate all parts before JSON pretty-printing, and fall back to raw text on parse failure (same as `ToolUseBlock` in the frontend).
- **[Multiple tool_calls in a single response]** → OpenAI can return multiple tool calls in one message. Mitigation: iterate over the `tool_calls` array and emit a section marker for each, separated by dividers — same pattern as Anthropic's multiple content blocks.
- **[OpenAI function calling (legacy)]** → The older `function_call` field is deprecated in favor of `tool_calls`. Mitigation: handle `function_call` as a single-entry tool_calls for backward compat, but don't over-engineer.
