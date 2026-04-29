## MODIFIED Requirements

### Requirement: Format Anthropic streaming responses
The contentview SHALL parse Anthropic SSE streaming events and reconstruct the complete response, including thinking blocks and tool use blocks in addition to text content.

#### Scenario: Anthropic streaming reconstruction with thinking
- **WHEN** an Anthropic streaming response contains a thinking content block (index 0) with `thinking_delta` fragments followed by a text content block (index 1) with `text_delta` fragments
- **THEN** the contentview SHALL output a thinking section with all thinking text, then the assistant role label with all text content

#### Scenario: Anthropic streaming reconstruction with tool use
- **WHEN** an Anthropic streaming response contains a text block (index 0) and a tool_use block (index 1) with `input_json_delta` fragments for tool "Read"
- **THEN** the contentview SHALL output the text content under the assistant role label, followed by a tool use section marker with the tool name and reconstructed JSON input

#### Scenario: Anthropic streaming reconstruction with thinking, text, and tool use
- **WHEN** an Anthropic streaming response contains thinking (index 0), text (index 1), and tool_use (index 2)
- **THEN** the contentview SHALL output all three sections in order: thinking section, assistant text, and tool use section

### Requirement: Format Anthropic Messages API requests
The contentview SHALL format Anthropic Messages API response bodies, rendering thinking blocks and tool use blocks from the `content` array in addition to text blocks.

#### Scenario: Anthropic response with thinking and text content blocks
- **WHEN** an Anthropic response body contains `{"content": [{"type": "thinking", "thinking": "Let me think..."}, {"type": "text", "text": "Hello!"}], "model": "claude-3-opus"}`
- **THEN** the contentview SHALL render the thinking block in a thinking section, then the text block under the assistant role label

#### Scenario: Anthropic response with tool use content block
- **WHEN** an Anthropic response body contains `{"content": [{"type": "text", "text": "Let me check."}, {"type": "tool_use", "id": "call_abc", "name": "Read", "input": {"file_path": "/test.py"}}], "model": "claude-3-opus"}`
- **THEN** the contentview SHALL render the text block under the assistant role label, followed by a tool use section with tool name "Read" and the JSON input
