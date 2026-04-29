## Context

The AI Chat viewer already supports parsing OpenAI and Anthropic API traffic and rendering conversations in a chat-style UI. The Anthropic SSE parser (`_parse_anthropic_stream`) currently only handles `text_delta` events, discarding `thinking_delta` (extended reasoning) and `input_json_delta` (tool use) events. The frontend `AiChatMessage` type only stores a single string `content` field, with no concept of multiple content block types.

Claude models produce three content block types in streaming responses:
1. **thinking** — `content_block_start` with `type: "thinking"`, followed by `thinking_delta` fragments
2. **text** — `content_block_start` with `type: "text"`, followed by `text_delta` fragments
3. **tool_use** — `content_block_start` with `type: "tool_use"` + tool name/id, followed by `input_json_delta` fragments

Non-streaming Anthropic responses also include these types in the `content` array.

## Goals / Non-Goals

**Goals:**
- Parse and reconstruct thinking blocks from Anthropic SSE streams
- Parse and reconstruct tool use blocks (name + JSON input) from Anthropic SSE streams
- Include thinking and tool use blocks in non-streaming Anthropic response output
- Render thinking blocks in the frontend as collapsible sections
- Render tool use blocks in the frontend with tool name and formatted JSON input
- Maintain backward compatibility — existing text-only messages render identically

**Non-Goals:**
- Support for OpenAI reasoning/tool use streaming (different format, future work)
- Real-time streaming display (mitmproxy captures completed responses)
- Executing or simulating tool calls
- Rendering tool result content (already handled by existing `_format_content`)

## Decisions

### 1. Use indexed content block tracking in SSE parser

**Decision**: Track content blocks by index in `_parse_anthropic_stream`, accumulating fragments per block into typed structures.

**Rationale**: Anthropic SSE events include an `index` field that groups deltas belonging to the same content block. By tracking blocks as `[{type, text, tool_name, tool_id, json_input}]`, we can handle an arbitrary mix of thinking, text, and tool_use blocks in any order.

**Alternative**: Parse linearly and emit markers inline. Rejected because it can't distinguish interleaved block types correctly when multiple blocks of the same type exist.

### 2. Use text markers in backend output for block type signaling

**Decision**: Emit structured text markers like `[Thinking]` and `[Tool Use: name]` in the contentview's text output, which the frontend parser already knows how to recognize.

**Rationale**: The architecture uses text as the transport between Python contentview and React frontend. Adding new markers is consistent with how `[Streamed]`, `[Tool Use: name]`, and `[Tool Result: id]` already work. No protocol changes needed.

**Format**:
```
── Thinking ──
<thinking text>
────
```
and:
```
── Tool Use: Read ──
{"file_path": "/path/to/file"}
────
```

### 3. Frontend model: content blocks array per message

**Decision**: Extend `AiChatMessage` to include an optional `blocks` array of typed content blocks, while keeping the `content` string for backward compatibility.

**Rationale**: A single message may contain multiple block types (thinking + text + tool_use). The `blocks` array preserves this structure while `content` remains the fallback for simple text messages.

**Types**:
```typescript
type ContentBlock = { type: "text"; text: string }
  | { type: "thinking"; text: string }
  | { type: "tool_use"; name: string; id: string; input: string };
```

### 4. Thinking blocks are collapsible, tool use blocks are expandable

**Decision**: Thinking blocks render collapsed by default with a toggle. Tool use blocks render with the tool name visible and JSON input in a collapsible code block.

**Rationale**: Thinking content is often long and secondary to the main response. Tool use blocks need the name visible at a glance but JSON input is detail-level.

## Risks / Trade-offs

- **Marker collision**: The `── Section ──` marker format could theoretically appear in AI-generated content. Mitigation: The markers use the Unicode box-drawing character `─` (U+2500) repeated 60 times, which is unlikely in natural text.
- **Large thinking blocks**: Extended thinking can be very large (10K+ tokens). Mitigation: Default collapsed state prevents layout explosion.
- **Partial JSON in tool use**: Streaming tool use input is built from `input_json_delta` fragments. A truncated capture could leave invalid JSON. Mitigation: Wrap JSON parse in try/catch and display raw text on failure.
