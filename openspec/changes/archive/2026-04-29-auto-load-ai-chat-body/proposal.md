## Why

When viewing AI chat content (OpenAI/Anthropic API calls) in the mitmproxy web UI, large bodies are truncated and require manual "Show more" clicks to see the full conversation. This is disruptive when reviewing AI chat exchanges — users almost always want to see the complete conversation, not fragmented pieces. The current line-limit behavior makes sense for generic content but is counterproductive for structured chat data.

## What Changes

- When the active content view is "AI Chat", bypass the default line limit (`content_view_lines_cutoff`) and load all content in a single request
- Remove the "Show more" button from `AiChatView` since all content is loaded upfront
- This applies to HTTP request/response bodies and WebSocket/TCP/UDP messages when AI chat content is detected

## Capabilities

### New Capabilities
- `ai-chat-full-load`: Auto-load all AI chat content without line truncation, bypassing the standard progressive loading mechanism

### Modified Capabilities

## Impact

- **Frontend**: `HttpMessage.tsx` (maxLines initialization), `AiChatView.tsx` (message slicing), `ContentRenderer.tsx` (routing to AiChatView), `Messages.tsx` (WebSocket messages)
- **Backend**: No changes needed — the backend already supports omitting the `?lines=` parameter to return all content
- **Performance**: For very large AI chat conversations, this means more data transferred upfront. This is acceptable since AI chat content is typically not excessively large compared to raw data dumps.
