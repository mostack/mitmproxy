## 1. Backend: OpenAI non-streaming tool_calls

- [x] 1.1 Add `_format_openai_tool_calls()` helper in `_view_ai_chat.py` that takes a `tool_calls` array and emits `── Tool Use: <name> ──` sections with formatted JSON arguments
- [x] 1.2 Update `_prettify_openai_response()` to call the helper when `message.tool_calls` is present, rendering text content first then tool call sections
- [x] 1.3 Handle legacy `function_call` field by converting it to a single tool call section
- [x] 1.4 Add `finish_reason` to the `Stop Reason:` metadata line and `refusal` to message content in `_prettify_openai_response()`

## 2. Backend: OpenAI streaming tool_calls

- [x] 2.1 Add `_OpenAIToolCall` dataclass and update `_parse_openai_stream()` to track `delta.tool_calls` by index, accumulating `function.name` and `function.arguments` fragments
- [x] 2.2 Update `_prettify_stream()` OpenAI branch to render reassembled tool calls as `── Tool Use: <name> ──` sections alongside any text content
- [x] 2.3 Extract `finish_reason` from the final streaming chunk and emit `Stop Reason:` metadata

## 3. Backend: OpenAI request tool role messages

- [x] 3.1 Update `_prettify_request()` to render `role: "tool"` messages with `tool_call_id` context (for request messages that carry tool results back to the API)

## 4. Tests

- [x] 4.1 Add test cases in `test__view_ai_chat.py` for non-streaming OpenAI response with single and multiple `tool_calls`
- [x] 4.2 Add test cases for OpenAI response with `tool_calls` alongside text content
- [x] 4.3 Add test cases for OpenAI response with legacy `function_call`
- [x] 4.4 Add test cases for OpenAI streaming with `delta.tool_calls` fragments (single and multiple tool calls)
- [x] 4.5 Add test cases for `finish_reason` and `refusal` metadata rendering
- [x] 4.6 Add test case for `role: "tool"` request messages with `tool_call_id`
