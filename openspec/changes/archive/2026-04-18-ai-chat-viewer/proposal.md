## Why

When debugging or developing applications that use OpenAI or Anthropic chat APIs, the raw JSON request/response bodies are hard to read — especially for multi-turn conversations and streaming responses. There is no built-in way in mitmproxy to render these chat messages in a human-friendly format. Developers currently have to manually parse JSON to understand the conversation flow.

## What Changes

- Add a new contentview that detects OpenAI and Anthropic chat API requests/responses based on their JSON body structure (not domain names), and renders them as readable chat-style output
- Support both non-streaming and streaming (SSE) response formats for both providers
- Auto-detection logic that identifies the protocol by inspecting the JSON payload structure — e.g., OpenAI requests contain `{"messages": [...], "model": "gpt-*"}` with roles like `system`/`user`/`assistant`, while Anthropic requests contain `{"messages": [...], "model": "claude-*"}` with a separate `system` top-level field
- Enhance the web frontend `ContentRenderer` to render a rich chat UI component when this contentview is active (markdown rendering, code block highlighting, role labels, avatar indicators)

## Capabilities

### New Capabilities
- `ai-chat-detection`: Protocol detection logic that examines JSON body structure to identify OpenAI vs Anthropic chat API formats, supporting both request and response payloads including streaming SSE
- `ai-chat-contentview`: A mitmproxy contentview that formats detected AI chat messages into a human-readable text representation, working in both console and web UI
- `ai-chat-web-ui`: Custom React component for the web frontend that renders AI chat messages with a rich, conversation-style layout including markdown support and code highlighting

### Modified Capabilities
<!-- No existing spec-level behavior changes required -->

## Impact

- **New files**: `mitmproxy/contentviews/_view_ai_chat.py` (contentview), `web/src/js/components/contentviews/AiChatView.tsx` (React component)
- **Modified files**: `web/src/js/components/contentviews/ContentRenderer.tsx` (add routing for the new view), `mitmproxy/contentviews/__init__.py` (register new contentview)
- **Dependencies**: No new Python dependencies; frontend may need a markdown rendering library (e.g., `react-markdown` with syntax highlighting plugin)
- **APIs**: The contentview integrates with the existing contentview registry and web API — no new endpoints needed
