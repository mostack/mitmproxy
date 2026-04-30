## 1. Backend: Add structured content formatting to _prettify_request

- [x] 1.1 Add a `_format_structured_content` helper that iterates a list of content blocks and emits section markers (`── Thinking ──`, `── Tool Use: <name> ──`, `── Tool Result: <id> ──`) with dividers, matching the output format of `_prettify_anthropic_response`
- [x] 1.2 Update `_prettify_request` to detect when a message's `content` is a list of dicts (structured blocks) and call `_format_structured_content` instead of `_format_content`; fall back to `_format_content` for string content

## 2. Verification

- [x] 2.1 Verify that an Anthropic request with assistant thinking blocks renders with `── Thinking ──` markers and the frontend shows collapsible ThinkingBlock components
- [x] 2.2 Verify that an Anthropic request with assistant tool_use blocks renders with `── Tool Use: <name> ──` markers and the frontend shows ToolUseBlock components
- [x] 2.3 Verify that OpenAI requests (string content) still render identically to before (flat text)
- [x] 2.4 Verify that user messages with tool_result blocks render with `── Tool Result: <id> ──` markers
