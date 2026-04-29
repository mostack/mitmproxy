## ADDED Requirements

### Requirement: Parse thinking blocks from Anthropic SSE streams
The backend SSE parser SHALL recognize `content_block_start` events with `type: "thinking"` and accumulate subsequent `thinking_delta` fragments into a complete thinking text for that block.

#### Scenario: Single thinking block followed by text
- **WHEN** an Anthropic SSE stream contains a `content_block_start` at index 0 with `type: "thinking"`, followed by multiple `thinking_delta` events, then a `content_block_stop`, followed by a text block at index 1
- **THEN** the parser SHALL reconstruct the full thinking text from all `thinking_delta` fragments and include it as a thinking content block alongside the text content

#### Scenario: Multiple thinking blocks interleaved with text
- **WHEN** an Anthropic SSE stream contains thinking at index 0, text at index 1, thinking at index 2
- **THEN** the parser SHALL preserve the block order and reconstruct each thinking block independently

### Requirement: Include thinking blocks in non-streaming Anthropic responses
The contentview SHALL output thinking blocks from non-streaming Anthropic responses where the `content` array contains blocks with `type: "thinking"`.

#### Scenario: Non-streaming response with thinking
- **WHEN** an Anthropic non-streaming response contains `{"content": [{"type": "thinking", "thinking": "Let me reason..."}, {"type": "text", "text": "The answer is 42"}]}`
- **THEN** the contentview SHALL output a thinking section marker followed by the thinking text, then the text content

### Requirement: Render thinking blocks as collapsible sections in the frontend
The `AiChatView` component SHALL render thinking blocks as collapsible sections, collapsed by default, with a "Thinking" label and toggle icon.

#### Scenario: Thinking block display
- **WHEN** an assistant message contains a thinking content block
- **THEN** the component SHALL render a collapsible section labeled "Thinking" (collapsed by default) that, when expanded, shows the thinking text with markdown rendering

#### Scenario: Multiple thinking blocks in one message
- **WHEN** an assistant message contains multiple thinking blocks
- **THEN** each block SHALL be rendered as an independent collapsible section
