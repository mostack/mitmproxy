## 1. Protocol Detection Module

- [x] 1.1 Create `mitmproxy/contentviews/_view_ai_chat.py` with the `AiChatContentview` class skeleton, implementing the `Contentview` protocol (`name`, `syntax_highlight`, `prettify`, `render_priority`)
- [x] 1.2 Implement `render_priority()` — parse JSON body, detect OpenAI request format (`"messages"` array + `"model"` with known patterns or `/chat/completions` path), return priority 3 on match, 0 otherwise
- [x] 1.3 Implement Anthropic request detection in `render_priority()` — detect `"messages"` array + top-level `"system"` field + `"model"` matching `claude-*`
- [x] 1.4 Implement OpenAI response detection in `render_priority()` — detect `"choices"` array with `"message"` objects, or SSE stream with `"choices"` containing `"delta"` objects
- [x] 1.5 Implement Anthropic response detection in `render_priority()` — detect `"content"` array with typed blocks + `"model"` matching `claude-*`, or SSE stream with `content_block_delta` events
- [x] 1.6 Add graceful error handling — return priority 0 for invalid JSON, malformed payloads, or non-chat APIs

## 2. OpenAI Format Rendering

- [x] 2.1 Implement `prettify()` for OpenAI requests — render each message in the `"messages"` array with role labels (`[System]`, `[User]`, `[Assistant]`, `[Tool]`) and content, separated by visual dividers
- [x] 2.2 Add multimodal content rendering for OpenAI — handle message content as array of typed parts (`text`, `image_url`, `image`) with type indicators
- [x] 2.3 Implement `prettify()` for OpenAI non-streaming responses — render assistant message content, model name, and usage statistics (prompt/completion/total tokens)
- [x] 2.4 Implement OpenAI streaming response parsing — split SSE body on `data:` lines, extract `delta.content` fragments, concatenate into complete message, render as assistant response with `[Streamed]` indicator

## 3. Anthropic Format Rendering

- [x] 3.1 Implement `prettify()` for Anthropic requests — render top-level `"system"` field as `[System]` first, then render messages array with role labels
- [x] 3.2 Implement `prettify()` for Anthropic non-streaming responses — render content blocks by type (`text`, `tool_use`, etc.), display model name and usage statistics (input/output tokens)
- [x] 3.3 Implement Anthropic streaming response parsing — parse `message_start`, `content_block_start`, `content_block_delta`, `message_stop` events, concatenate text deltas, render as complete response with `[Streamed]` indicator

## 4. Contentview Registration

- [x] 4.1 Register `AiChatContentview` in `mitmproxy/contentviews/__init__.py` by importing and calling `contentviews.add()`
- [x] 4.2 Verify the contentview appears in the web UI view selector dropdown and is auto-selected for AI chat traffic

## 5. Web UI — AiChatView Component

- [x] 5.1 Create `web/src/js/components/contentviews/AiChatView.tsx` — skeleton component that accepts `ContentViewData` and renders a conversation layout
- [x] 5.2 Implement conversation-style message rendering — distinct visual styles for system (gray/gear icon), user (right-aligned/user icon), and assistant (left-aligned/bot icon) messages
- [x] 5.3 Add markdown rendering support — integrate `react-markdown` (lazy-loaded) for rendering message content with bold, italic, lists, links, and fenced code blocks with syntax highlighting
- [x] 5.4 Add metadata display section — show model name, detected provider (OpenAI/Anthropic), and token usage statistics for responses; show model name and key parameters for requests
- [x] 5.5 Add streaming indicator — display a visual tag when the response was reconstructed from a streaming SSE response

## 6. Web UI — ContentRenderer Integration

- [x] 6.1 Modify `web/src/js/components/contentviews/ContentRenderer.tsx` to detect the `AI Chat` contentview name and render `AiChatView` component instead of the standard `<pre>` block
- [x] 6.2 Implement lazy loading — use `React.lazy()` and `Suspense` to code-split the `AiChatView` component and its markdown dependencies from the main bundle
- [x] 6.3 Ensure the component fetches raw content independently for rich rendering — the web component parses the raw request/response JSON to build the conversation UI, while the contentview's text output serves as fallback

## 7. Testing and Verification

- [x] 7.1 Write unit tests for protocol detection — test `render_priority()` with sample OpenAI/Anthropic request and response bodies, edge cases (unknown models, malformed JSON, non-chat APIs)
- [x] 7.2 Write unit tests for `prettify()` — verify formatted output for multi-turn OpenAI conversations, Anthropic conversations with system prompts, streaming responses, and multimodal content
- [ ] 7.3 Manual end-to-end test — configure mitmproxy with the contentview, intercept real OpenAI and Anthropic API calls, verify the web UI displays the rich chat view correctly
