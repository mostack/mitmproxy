## Context

mitmproxy is a popular HTTP/HTTPS proxy used for debugging and testing. It has a contentview system that formats HTTP bodies into human-readable text (JSON, GraphQL, images, etc.), and a web UI built with React that renders these views in `<pre>` blocks. Currently, there is no specialized viewer for AI chat API traffic (OpenAI Chat Completions, Anthropic Messages API).

Developers intercepting AI API calls see raw JSON like `{"messages":[{"role":"user","content":"hello"}],"model":"gpt-4o"}` which is hard to read, especially for multi-turn conversations and streaming SSE responses.

## Goals / Non-Goals

**Goals:**
- Detect OpenAI Chat Completions API and Anthropic Messages API by inspecting JSON body structure (not URL/domain)
- Render requests as a readable conversation showing system prompt and user/assistant message turns
- Render non-streaming responses as assistant replies with usage stats
- Render streaming SSE responses by concatenating delta chunks into complete messages
- Provide a rich chat-style React component in the web UI with markdown rendering
- Work as a standard mitmproxy contentview (auto-detectable, selectable in the view dropdown)
- Support both providers' API formats transparently

**Non-Goals:**
- Supporting non-chat AI APIs (embeddings, fine-tuning, moderations, etc.)
- Modifying or intercepting AI API traffic
- Authentication or API key management
- Supporting providers beyond OpenAI and Anthropic (extensible architecture but not implementing others)
- Console/terminal rich rendering (console output will be formatted text only)

## Decisions

### Decision 1: Protocol detection via JSON body structure

**Choice**: Inspect the JSON body fields to determine the protocol, using URL path as a secondary signal.

**Rationale**: The user explicitly requested detection not based solely on domain names. Domains can be custom (Azure OpenAI uses `*.openai.azure.com`, Anthropic can be behind proxies). The JSON body structure is the most reliable signal:
- **OpenAI request**: Has `"messages"` array with `{"role": "...", "content": "..."}` objects AND `"model"` field matching `gpt-*`, `o1-*`, `o3-*`, `chatgpt-*`, etc. OR has `"messages"` array with the characteristic OpenAI format (roles include `system` in the messages array itself).
- **Anthropic request**: Has `"messages"` array AND a separate top-level `"system"` field (not in messages) AND `"model"` matching `claude-*`. Anthropic uses `"system"` as a top-level parameter, not as a message role.
- **OpenAI response**: Has `"choices"` array with `"message"` objects containing `"role"` and `"content"` fields, plus `"model"` and `"usage"` fields.
- **Anthropic response**: Has `"content"` array with typed content blocks (e.g., `{"type": "text", "text": "..."}`) AND `"model"` matching `claude-*`, OR has `"role": "assistant"` at the top level.
- **Streaming detection**: Content-Type `text/event-stream` with SSE lines containing `data:` followed by JSON with recognizable delta structures.

**Alternative considered**: URL pattern matching only — rejected because of custom domains and proxy setups.

### Decision 2: Contentview as the integration point

**Choice**: Implement as a standard mitmproxy contentview registered via `contentviews.add()`.

**Rationale**: This is the natural extension point. Contentviews are auto-discovered, work in both console and web UI, and are selectable via the view dropdown. The contentview will return formatted text for the console, and the web frontend will detect the contentview name to render the rich React component instead.

### Decision 3: Streaming response handling

**Choice**: Parse SSE chunks in the contentview's `prettify()` method by splitting on `data:` prefixes and reconstructing the full message.

**Rationale**: OpenAI streaming sends `data: {"choices":[{"delta":{"content":"..."}}]}` lines. Anthropic streaming sends different event types (`content_block_delta`, `message_start`, etc.). The contentview will parse these SSE streams and reconstruct the complete assistant message. For the web UI, we can also add a tab that shows the raw SSE events.

### Decision 4: Web UI custom React component

**Choice**: Extend `ContentRenderer.tsx` to detect the `AI Chat` contentview name and render a custom `AiChatView` component with markdown support.

**Rationale**: The current `ContentRenderer` renders everything in `<pre>` tags. For AI chat, we need conversation bubbles, markdown rendering, and code highlighting. By routing on contentview name, we keep the existing system intact while adding rich rendering. The contentview's `prettify()` output will be structured text that the React component can parse, or we can emit a structured JSON string that the component deserializes.

**Alternative considered**: Pure text-based formatting only — rejected because it defeats the purpose of a "friendly interface".

### Decision 5: Structured output format from contentview

**Choice**: The contentview's `prettify()` method will output a structured JSON string containing parsed messages, which the web UI component can deserialize and render richly. The fallback text representation (for console) will be formatted plaintext.

**Rationale**: We need both a console-friendly text output and a web-friendly structured output. By embedding a JSON structure in the prettify output (with a recognizable prefix), the web component can detect and parse it, while the console just shows the human-readable text. Actually, the simpler approach: the contentview returns formatted text (works in console), and the web component independently fetches the raw content via the existing API and does its own parsing/rich rendering. This avoids coupling.

**Final approach**: The contentview returns nicely formatted text for the console. The web UI's `AiChatView` component fetches the raw request/response content directly and does its own rich rendering. The contentview serves as the detection layer and console display.

## Risks / Trade-offs

- **[Large payloads]** Some AI responses can be very large (100K+ tokens). The contentview must handle large payloads gracefully — truncate or paginate in the UI. → Mitigation: Set reasonable display limits and add a "show full content" option.

- **[Protocol changes]** OpenAI and Anthropic may change their API formats. → Mitigation: Make detection logic configurable and fall back gracefully to the standard JSON view when the format is unrecognized.

- **[Streaming SSE parsing complexity]** SSE streams can be incomplete or malformed. → Mitigation: Handle parsing errors gracefully and show partial results with a warning.

- **[Frontend bundle size]** Adding markdown rendering (react-markdown + syntax highlighter) increases bundle size. → Mitigation: Use dynamic imports / code splitting to lazy-load the chat view component.

- **[Contentview priority conflict]** Must have higher priority than the generic JSON contentview (priority=1) and GraphQL (priority=2). → Mitigation: Set priority to 3 for AI chat detection.
