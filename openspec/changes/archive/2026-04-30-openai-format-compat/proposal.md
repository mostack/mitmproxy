## Why

The AI Chat contentview currently provides rich rendering for Anthropic responses (thinking blocks, tool_use with structured JSON) but renders OpenAI responses as flat text. OpenAI API responses can contain `tool_calls` arrays in messages and streaming `delta.tool_calls` with function call fragments — none of which are parsed into the structured section format. This means OpenAI tool-calling conversations lose the collapsible thinking/tool-use UI that Anthropic conversations already enjoy.

## What Changes

- Parse `message.tool_calls` from OpenAI non-streaming responses into structured `── Tool Use: <name> ──` sections with formatted JSON input
- Parse `delta.tool_calls` from OpenAI SSE streams, reassembling fragmented `function.arguments` across chunks, and render them as structured tool use blocks
- Display `finish_reason: "tool_calls"` as a meaningful stop reason badge (not just inline text)
- Handle `message.refusal` field when present in OpenAI responses
- Update the frontend `parseAiChatContent` to also recognize `── Tool Result: <id> ──` sections produced by tool call results

## Capabilities

### New Capabilities

- `openai-tool-calls`: Structured rendering of OpenAI tool_calls in both non-streaming and streaming responses, mirroring the existing Anthropic tool_use rendering

### Modified Capabilities

- `tool-use-renderer`: Extend to handle tool_result blocks that originate from OpenAI tool_calls (matching by tool_call ID)

## Impact

- **Python backend**: `mitmproxy/contentviews/_view_ai_chat.py` — `_prettify_openai_response()`, `_parse_openai_stream()`, and new helper `_format_openai_tool_calls()`
- **Frontend**: `web/src/js/components/contentviews/AiChatView.tsx` — `parseAiChatContent()` section marker patterns, `ToolUseBlock` component
- **Tests**: `test/mitmproxy/contentviews/test__view_ai_chat.py` — new test cases for OpenAI tool calls and streaming tool calls
