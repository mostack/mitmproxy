## MODIFIED Requirements

### Requirement: Custom React component for AI Chat rendering
The web frontend SHALL include a custom `AiChatView` React component that renders AI chat messages in a conversation-style layout, supporting multiple content block types per message (text, thinking, tool_use).

#### Scenario: Component activation
- **WHEN** the selected contentview is `AI Chat`
- **THEN** the `ContentRenderer` SHALL render the `AiChatView` component instead of the standard `<pre>` text block

#### Scenario: Component fallback
- **WHEN** the contentview is any name other than `AI Chat`
- **THEN** the `ContentRenderer` SHALL render the standard text content as it does today

### Requirement: Conversation-style message bubbles
The `AiChatView` component SHALL render each message as a visually distinct bubble/row with role indicators and content, supporting multiple content block types.

#### Scenario: Message with thinking and text blocks
- **WHEN** an assistant message contains both thinking and text content blocks
- **THEN** the component SHALL render the thinking block as a collapsible section (collapsed by default) above the text content within the same message bubble

#### Scenario: Message with tool use blocks
- **WHEN** an assistant message contains tool use content blocks
- **THEN** the component SHALL render each tool use block as a styled card with a tool icon, tool name, and formatted JSON input

#### Scenario: Message with only text (backward compatibility)
- **WHEN** an assistant message contains only a text content block (no thinking or tool use)
- **THEN** the component SHALL render it identically to the current single-string content rendering

### Requirement: Display AI request metadata
The `AiChatView` component SHALL display relevant metadata for AI chat API interactions.

#### Scenario: Model and usage display for responses
- **WHEN** displaying a response from an AI chat API
- **THEN** the component SHALL show the model name and token usage (input tokens, output tokens) in a metadata section

#### Scenario: Request parameters display
- **WHEN** displaying a request to an AI chat API
- **THEN** the component SHALL show the model name, detected provider (OpenAI or Anthropic), and key parameters (temperature, max_tokens if present)
