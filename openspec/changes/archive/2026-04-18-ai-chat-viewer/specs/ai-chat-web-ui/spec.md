## ADDED Requirements

### Requirement: Custom React component for AI Chat rendering
The web frontend SHALL include a custom `AiChatView` React component that renders AI chat messages in a conversation-style layout, distinct from the standard `<pre>` text rendering.

#### Scenario: Component activation
- **WHEN** the selected contentview is `AI Chat`
- **THEN** the `ContentRenderer` SHALL render the `AiChatView` component instead of the standard `<pre>` text block

#### Scenario: Component fallback
- **WHEN** the contentview is any name other than `AI Chat`
- **THEN** the `ContentRenderer` SHALL render the standard text content as it does today

### Requirement: Conversation-style message bubbles
The `AiChatView` component SHALL render each message as a visually distinct bubble/row with role indicators and content.

#### Scenario: Role-based styling
- **WHEN** displaying a message with role `system`
- **THEN** the message SHALL be rendered with a distinct style (e.g., gray background, gear icon) to differentiate it from user and assistant messages

#### Scenario: User message rendering
- **WHEN** displaying a message with role `user`
- **THEN** the message SHALL be rendered with right-aligned styling (or a distinct color) with a user icon/label

#### Scenario: Assistant message rendering
- **WHEN** displaying a message with role `assistant`
- **THEN** the message SHALL be rendered with left-aligned styling (or a distinct color) with an assistant icon/label

### Requirement: Markdown rendering in chat messages
The `AiChatView` component SHALL render message content as markdown, supporting code blocks, bold, italic, lists, and links.

#### Scenario: Code block rendering
- **WHEN** an assistant message contains a fenced code block with a language specifier (e.g., `` ```python ... ``` ``)
- **THEN** the component SHALL render the code block with syntax highlighting for the specified language

#### Scenario: Inline markdown rendering
- **WHEN** a message contains inline markdown formatting (bold, italic, inline code, links)
- **THEN** the component SHALL render these elements with appropriate styling

### Requirement: Display AI request metadata
The `AiChatView` component SHALL display relevant metadata for AI chat API interactions.

#### Scenario: Model and usage display for responses
- **WHEN** displaying a response from an AI chat API
- **THEN** the component SHALL show the model name and token usage (input tokens, output tokens) in a metadata section

#### Scenario: Request parameters display
- **WHEN** displaying a request to an AI chat API
- **THEN** the component SHALL show the model name, detected provider (OpenAI or Anthropic), and key parameters (temperature, max_tokens if present)

### Requirement: Streaming response visualization
The `AiChatView` component SHALL handle streaming SSE responses by displaying the reconstructed complete message.

#### Scenario: Streaming response display
- **WHEN** the contentview detects and reconstructs a streaming response
- **THEN** the `AiChatView` component SHALL render the reconstructed message as a standard assistant message with an indicator that it was originally streamed

### Requirement: Lazy loading of the chat view component
The `AiChatView` component and its markdown rendering dependencies SHALL be loaded lazily to avoid increasing the initial bundle size.

#### Scenario: Code splitting
- **WHEN** the web application loads initially
- **THEN** the `AiChatView` component and markdown rendering libraries SHALL NOT be included in the main bundle; they SHALL be loaded on demand when the `AI Chat` contentview is first activated
