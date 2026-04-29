## 1. Backend: SSE Parser Extension

- [x] 1.1 Refactor `_parse_anthropic_stream` to return a list of typed content blocks (thinking, text, tool_use) indexed by block index instead of a single concatenated string
- [x] 1.2 Add `thinking_delta` fragment accumulation: when `content_block_start` has `type: "thinking"`, collect all subsequent `thinking_delta` events for that block index
- [x] 1.3 Add `input_json_delta` fragment accumulation: when `content_block_start` has `type: "tool_use"`, collect tool name/id and all subsequent `input_json_delta` events for that block index
- [x] 1.4 Add unit tests for the new SSE parser behavior (thinking only, tool_use only, mixed blocks, multiple tool_use blocks, empty tool input)

## 2. Backend: Contentview Output Format

- [x] 2.1 Update `_prettify_stream` to emit thinking sections using `── Thinking ──` markers and tool use sections using `── Tool Use: <name> ──` markers from the parsed content blocks
- [x] 2.2 Update `_prettify_anthropic_response` to render thinking blocks (`type: "thinking"`) and tool use blocks from non-streaming response content arrays with the same marker format
- [x] 2.3 Add unit tests for the new output format (streaming with thinking, streaming with tool use, non-streaming with thinking, non-streaming with tool use, mixed blocks)

## 3. Frontend: Type Model and Parser

- [x] 3.1 Extend `AiChatMessage` type to include an optional `blocks` array of typed content blocks (`{ type: "text", text }`, `{ type: "thinking", text }`, `{ type: "tool_use", name, id, input }`)
- [x] 3.2 Update `parseAiChatContent` to recognize `── Thinking ──` and `── Tool Use: <name> ──` section markers and parse them into structured content blocks
- [x] 3.3 Handle JSON parse errors in tool use input gracefully (display raw text with warning)

## 4. Frontend: Rendering Components

- [x] 4.1 Create a `ThinkingBlock` sub-component that renders a collapsible section with "Thinking" label, collapsed by default, with markdown rendering when expanded
- [x] 4.2 Create a `ToolUseBlock` sub-component that renders a styled card with tool icon, tool name, and JSON input in a formatted code block
- [x] 4.3 Update `MessageBubble` to render the `blocks` array when present (thinking blocks first, then text, then tool use blocks), falling back to current string rendering when `blocks` is absent

## 5. Frontend: Styles

- [x] 5.1 Add CSS styles for thinking block: collapsible container, toggle button, label with icon, content area with muted background
- [x] 5.2 Add CSS styles for tool use block: card container, tool name header, JSON code block, warning indicator for invalid JSON

## 6. Build and Integration

- [x] 6.1 Rebuild the frontend bundle (`npm run build` in `web/`) to include the updated `AiChatView` component
- [x] 6.2 Verify end-to-end: open mitmproxy web UI, capture Anthropic API traffic with thinking and tool use, confirm rendering in AI Chat view
