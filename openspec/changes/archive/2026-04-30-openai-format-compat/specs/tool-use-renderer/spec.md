## MODIFIED Requirements

### Requirement: Output tool use blocks in backend contentview text
The contentview SHALL emit tool use blocks from both streaming and non-streaming responses, for both Anthropic and OpenAI APIs, using a structured text marker format.

#### Scenario: Tool use marker format (Anthropic)
- **WHEN** an Anthropic tool use block with name "Read" and input `{"file_path": "/path/to/file"}` is rendered
- **THEN** the contentview SHALL output a section marker `── Tool Use: Read ──` followed by the JSON input, followed by a divider

#### Scenario: Tool use marker format (OpenAI)
- **WHEN** an OpenAI tool_call with `function.name: "get_weather"` and `function.arguments: '{"location": "Tokyo"}'` is rendered
- **THEN** the contentview SHALL output a section marker `── Tool Use: get_weather ──` followed by the JSON arguments, followed by a divider

#### Scenario: Tool result from OpenAI tool_calls
- **WHEN** an OpenAI request message has `role: "tool"` with `tool_call_id: "call_abc123"` and content containing the tool result
- **THEN** the contentview SHALL render it with the `🔧 [Tool]` role label and include the `tool_call_id` in the content

### Requirement: Render tool use blocks in the frontend
The `AiChatView` component SHALL render tool use blocks with the tool name as a header and the JSON input formatted in a code block, regardless of whether the source was Anthropic or OpenAI.

#### Scenario: Tool use block display (unchanged)
- **WHEN** an assistant message contains a tool use content block with name "Read" and input `{"file_path": "/path/to/file"}`
- **THEN** the component SHALL render a styled block with a tool icon, the tool name "Read", and the JSON input in a formatted code block

#### Scenario: Invalid JSON in tool use input (unchanged)
- **WHEN** a tool use content block has input that is not valid JSON (due to truncated capture or fragmented streaming)
- **THEN** the component SHALL display the raw input text in a code block with a warning indicator
