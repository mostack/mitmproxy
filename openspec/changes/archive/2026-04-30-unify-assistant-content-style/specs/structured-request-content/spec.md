## ADDED Requirements

### Requirement: Structured content blocks in request-body assistant messages use section markers

When `_prettify_request` encounters a message whose `content` is a list of structured blocks (Anthropic-style), it SHALL emit section markers (`── Thinking ──`, `── Tool Use: <name> ──`) matching the format produced by `_prettify_anthropic_response`, instead of flattening blocks into plain text via `_format_content`.

#### Scenario: Anthropic request with assistant thinking block
- **WHEN** an Anthropic request message has `role: "assistant"` and `content` is a list containing a block with `type: "thinking"`
- **THEN** the output SHALL include `── Thinking ──` marker followed by the thinking text, followed by a divider — matching the response format

#### Scenario: Anthropic request with assistant tool_use block
- **WHEN** an Anthropic request message has `role: "assistant"` and `content` is a list containing a block with `type: "tool_use"`
- **THEN** the output SHALL include `── Tool Use: <name> ──` marker followed by the JSON input, followed by a divider — matching the response format

### Requirement: Simple string content continues to use _format_content

When `_prettify_request` encounters a message whose `content` is a string (OpenAI-style or simple text), it SHALL continue to use `_format_content` for rendering.

#### Scenario: OpenAI request with string content
- **WHEN** an OpenAI request message has `content` as a string
- **THEN** the output SHALL be identical to the current behavior (flat text via `_format_content`)

### Requirement: tool_result blocks use a distinct section marker

When `_prettify_request` encounters a block with `type: "tool_result"` in a user message, it SHALL emit a `── Tool Result: <tool_use_id> ──` section marker.

#### Scenario: User message with tool_result block
- **WHEN** a request message has `role: "user"` and `content` is a list containing a block with `type: "tool_result"`
- **THEN** the output SHALL include `── Tool Result: <tool_use_id> ──` marker followed by the result content

### Requirement: Frontend renders request assistant messages identically to response

The frontend `parseAiChatContent` function SHALL produce the same `ContentBlock` structure for thinking and tool_use markers regardless of whether they appear in request or response formatted text.

#### Scenario: Parsing request with thinking marker
- **WHEN** the frontend parses text containing `── Thinking ──` emitted from the request formatting path
- **THEN** it SHALL produce a `{ type: "thinking", text: "..." }` ContentBlock — identical to parsing the same marker from a response
