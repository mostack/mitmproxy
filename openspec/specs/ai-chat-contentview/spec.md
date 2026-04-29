## ADDED Requirements

### Requirement: Register AI Chat contentview with the mitmproxy contentview registry
The system SHALL register a contentview named `AI Chat` with the mitmproxy contentview registry. The contentview SHALL be auto-selectable when AI chat API traffic is detected.

#### Scenario: Contentview appears in the view selector
- **WHEN** mitmproxy is running with the AI Chat contentview loaded
- **THEN** the contentview name `AI Chat` SHALL appear in the web UI's view selector dropdown alongside existing views like `JSON` and `Raw`

#### Scenario: Auto-selection for detected AI chat traffic
- **WHEN** an HTTP message is detected as an AI chat API request or response (per the ai-chat-detection spec)
- **THEN** the contentview registry SHALL auto-select the `AI Chat` contentview with a priority of 3 (higher than JSON's 1 and GraphQL's 2)

### Requirement: Format OpenAI Chat Completions requests as readable conversation
The contentview SHALL format OpenAI Chat Completions request bodies as a readable conversation showing each message with its role label.

#### Scenario: Multi-turn conversation rendering
- **WHEN** an OpenAI request body contains messages `[{"role":"system","content":"You are helpful"},{"role":"user","content":"Hello"},{"role":"assistant","content":"Hi there!"},{"role":"user","content":"What is 2+2?"}]`
- **THEN** the contentview SHALL render each message with a clear role label (e.g., `[System]`, `[User]`, `[Assistant]`, `[Tool]`) followed by the message content, separated by visual dividers

#### Scenario: Multimodal content rendering
- **WHEN** an OpenAI request message has content as an array of typed parts (e.g., `[{"type":"text","text":"describe this"},{"type":"image_url","image_url":{"url":"..."}}]`)
- **THEN** the contentview SHALL render each part with a type indicator (e.g., `[Text]`, `[Image URL]`, `[Image]`)

### Requirement: Format OpenAI Chat Completions responses
The contentview SHALL format OpenAI Chat Completions response bodies showing the assistant's message and usage statistics.

#### Scenario: Non-streaming response rendering
- **WHEN** an OpenAI response body contains `{"choices":[{"message":{"role":"assistant","content":"The answer is 4"}}],"usage":{"prompt_tokens":10,"completion_tokens":5,"total_tokens":15},"model":"gpt-4o"}`
- **THEN** the contentview SHALL render the assistant's message content AND display usage statistics (prompt tokens, completion tokens, total tokens) AND the model name

#### Scenario: Streaming response reconstruction
- **WHEN** an OpenAI streaming response contains multiple SSE chunks with `delta.content` fragments
- **THEN** the contentview SHALL concatenate all content fragments into a single complete message and render it as the assistant's response

### Requirement: Format Anthropic Messages API requests
The contentview SHALL format Anthropic Messages API request bodies as a readable conversation, handling the separate `system` parameter.

#### Scenario: Request with system prompt
- **WHEN** an Anthropic request body contains `{"system":"You are a helpful assistant","messages":[{"role":"user","content":"Hello"}],"model":"claude-3-opus"}`
- **THEN** the contentview SHALL render the system prompt first (labeled `[System]`) followed by the conversation messages

#### Scenario: Anthropic content blocks in response
- **WHEN** an Anthropic response body contains `{"content":[{"type":"text","text":"Hello!"}],"model":"claude-3-opus","usage":{"input_tokens":10,"output_tokens":5}}`
- **THEN** the contentview SHALL render each content block by type and display usage statistics

#### Scenario: Anthropic response with thinking and text content blocks
- **WHEN** an Anthropic response body contains `{"content": [{"type": "thinking", "thinking": "Let me think..."}, {"type": "text", "text": "Hello!"}], "model": "claude-3-opus"}`
- **THEN** the contentview SHALL render the thinking block in a thinking section, then the text block under the assistant role label

#### Scenario: Anthropic response with tool use content block
- **WHEN** an Anthropic response body contains `{"content": [{"type": "text", "text": "Let me check."}, {"type": "tool_use", "id": "call_abc", "name": "Read", "input": {"file_path": "/test.py"}}], "model": "claude-3-opus"}`
- **THEN** the contentview SHALL render the text block under the assistant role label, followed by a tool use section with tool name "Read" and the JSON input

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
