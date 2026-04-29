## Why

The AI Chat viewer currently only renders plain text content from Anthropic streaming responses. It ignores two important content block types that Claude models produce: **thinking blocks** (extended reasoning) and **tool use blocks** (function calls with partial JSON input). Users who capture Claude API traffic via mitmproxy cannot see what the model was thinking or which tools it called, making debugging and inspection incomplete.

## What Changes

- Extend `_parse_anthropic_stream` to capture `thinking_delta` events and reconstruct full thinking text alongside regular text content
- Extend `_parse_anthropic_stream` to capture `input_json_delta` events from `tool_use` content blocks, reconstructing the tool name and full JSON input
- Update `_prettify_stream` to output thinking blocks and tool use blocks in a structured text format that the frontend can parse
- Extend `AiChatMessage` type to support multiple content block types (text, thinking, tool_use)
- Update `parseAiChatContent` to recognize and parse thinking and tool use markers from the backend output
- Update `MessageBubble` to render thinking blocks (collapsible) and tool use blocks (with tool name + JSON input display)
- Add corresponding CSS styles for thinking and tool use visual elements

## Capabilities

### New Capabilities
- `thinking-block-renderer`: Parses and renders Anthropic thinking/reasoning content blocks in the AI Chat viewer, both from streaming and non-streaming responses
- `tool-use-renderer`: Parses and renders Anthropic tool use content blocks (name + JSON input) in the AI Chat viewer, both from streaming and non-streaming responses

### Modified Capabilities
- `ai-chat-contentview`: Backend contentview output format changes to include structured markers for thinking and tool use blocks
- `ai-chat-web-ui`: Frontend message model and rendering pipeline extended to support multiple content block types per message

## Impact

- **Backend**: `_view_ai_chat.py` — SSE parser, stream prettifier, and non-streaming response formatter
- **Frontend**: `AiChatView.tsx` — type definitions, content parser, MessageBubble component
- **Styles**: `ai-chat.less` — new CSS classes for thinking blocks and tool use blocks
- **Tests**: `test__view_ai_chat.py` — new test cases for thinking and tool use parsing
- **No breaking changes** — existing text-only messages continue to render identically
