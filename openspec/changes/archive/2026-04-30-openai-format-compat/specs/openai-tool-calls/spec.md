## ADDED Requirements

### Requirement: Parse tool_calls from OpenAI non-streaming responses
The backend SHALL extract the `tool_calls` array from OpenAI response messages and render each tool call as a structured `── Tool Use: <name> ──` section with formatted JSON arguments.

#### Scenario: Single tool call in response
- **WHEN** an OpenAI response contains `choices[0].message.tool_calls` with one entry having `function.name: "get_weather"` and `function.arguments: '{"location": "Tokyo"}'`
- **THEN** the contentview SHALL output `── Tool Use: get_weather ──` followed by the pretty-printed JSON arguments, followed by a divider

#### Scenario: Multiple tool calls in response
- **WHEN** an OpenAI response contains `choices[0].message.tool_calls` with two entries (e.g., "get_weather" and "get_forecast")
- **THEN** the contentview SHALL output a separate `── Tool Use: <name> ──` section for each tool call, each followed by its own divider

#### Scenario: Tool call alongside text content
- **WHEN** an OpenAI response contains both `message.content: "Let me check..."` and `message.tool_calls`
- **THEN** the contentview SHALL render the text content first, then the tool call sections after it

#### Scenario: Tool call with invalid JSON arguments
- **WHEN** a tool call has `function.arguments` that is not valid JSON
- **THEN** the contentview SHALL output the raw arguments string without pretty-printing

### Requirement: Parse tool_calls from OpenAI SSE streams
The streaming parser SHALL reassemble fragmented `delta.tool_calls` events into complete tool call blocks using the `index` field.

#### Scenario: Single tool call streamed in fragments
- **WHEN** an OpenAI SSE stream contains multiple chunks with `delta.tool_calls[0].function.arguments` carrying partial JSON strings (e.g., `'{"loc'`, `'ation":'`, `' "Tokyo"}'`)
- **THEN** the parser SHALL concatenate all fragments and render the complete tool call as a `── Tool Use: <name> ──` section with the reassembled JSON

#### Scenario: Multiple tool calls streamed simultaneously
- **WHEN** an OpenAI SSE stream interleaves fragments for `delta.tool_calls[0]` (name: "get_weather") and `delta.tool_calls[1]` (name: "get_forecast")
- **THEN** the parser SHALL track each tool call independently by index and render each as a separate tool use section

#### Scenario: Tool call name arrives in first chunk
- **WHEN** the first SSE chunk contains `delta.tool_calls[0]` with `function.name: "read_file"` but no `function.arguments`
- **THEN** the parser SHALL capture the tool name and wait for subsequent argument fragments

#### Scenario: Streamed tool call alongside text content
- **WHEN** an OpenAI SSE stream has both `delta.content` text fragments and `delta.tool_calls` fragments
- **THEN** the parser SHALL render the text content and tool call sections in the order they appear

### Requirement: Display finish_reason and refusal as metadata
The contentview SHALL surface OpenAI-specific metadata fields in the standard metadata header.

#### Scenario: finish_reason displayed as Stop Reason
- **WHEN** an OpenAI response has `choices[0].finish_reason: "tool_calls"`
- **THEN** the contentview SHALL output `Stop Reason: tool_calls` in the metadata section

#### Scenario: refusal displayed in message body
- **WHEN** an OpenAI response has `choices[0].message.refusal: "I cannot assist with that."`
- **THEN** the contentview SHALL include the refusal text in the message content

#### Scenario: finish_reason in streaming
- **WHEN** a streamed OpenAI response has a final chunk with `choices[0].finish_reason: "stop"`
- **THEN** the contentview SHALL output `Stop Reason: stop` in the metadata section

### Requirement: Handle legacy function_call field
The contentview SHALL handle the deprecated `function_call` field in OpenAI responses as a single tool call.

#### Scenario: Legacy function_call in non-streaming response
- **WHEN** an OpenAI response contains `message.function_call` with `name: "get_weather"` and `arguments: '{"city": "NYC"}'`
- **THEN** the contentview SHALL render it as a `── Tool Use: get_weather ──` section
