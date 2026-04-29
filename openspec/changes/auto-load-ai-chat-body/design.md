## Context

The mitmproxy web UI uses a progressive loading pattern for HTTP body content. The frontend fetches content with a `?lines=N` query parameter, where `N` starts at `content_view_lines_cutoff` (a server-side option). When content exceeds this limit, a "Show more" button appears, doubling the line budget on each click. This applies uniformly to all content types.

For AI chat content (OpenAI/Anthropic API calls), this behavior is undesirable. AI chat conversations are structured, self-contained exchanges that users want to see in full. The current truncation breaks the conversation flow and requires multiple clicks to see the complete exchange.

The AI chat view (`AiChatView.tsx`) receives already-truncated text and further slices it by `maxLines` for display. The standard content renderer (`ContentRenderer.tsx`) also applies line-by-line truncation. Both paths need adjustment.

## Goals / Non-Goals

**Goals:**
- Auto-load all AI chat content in a single request, bypassing the standard line limit
- Remove the "Show more" button from AI chat views
- Apply this behavior to both HTTP body views and WebSocket/TCP/UDP message views

**Non-Goals:**
- Changing the truncation behavior for non-AI-chat content views
- Modifying the backend line truncation logic (it already supports omitting `?lines=` for unlimited content)
- Adding pagination or virtual scrolling for very large chat conversations

## Decisions

### 1. Frontend-only change — pass `maxLines = Infinity` to backend

**Decision**: When the content view name is "AI Chat", pass a very large line count (or omit the `lines` parameter) so the backend returns all content.

**Rationale**: The backend `FlowContentView` in `app.py` truncates content based on the `?lines=` query parameter. If we pass a very large number, the backend returns everything. This avoids any backend changes.

**Alternative considered**: Add a backend flag like `?full=true`. Rejected because it requires backend changes and the `lines` parameter already effectively supports "no limit" when given a large number.

### 2. Detect AI Chat view in `HttpMessage.tsx` and `Messages.tsx`

**Decision**: Check if the current content view name is "AI Chat" and use `Infinity` as `maxLines` in that case. Pass this to `useContentView` which builds the URL with `?lines=`.

**Rationale**: `useContentView` already uses `maxLines` to construct the fetch URL. Setting it to `Infinity` means the URL won't include a meaningful line limit, and the backend returns all content. The `showMore` function becomes unnecessary for AI chat.

**Implementation**: In `HttpMessage.tsx`, after determining the current view name, conditionally set `maxLines` to `Infinity` for AI Chat. In `AiChatView.tsx`, stop slicing messages by `maxLines`.

### 3. Pass `maxLines` to `AiChatView` as a prop to control slicing

**Decision**: `AiChatView` already receives `maxLines` and `showMore` as props. When `maxLines` is `Infinity`, the `messages.slice(0, maxLines)` becomes a no-op since `Infinity` exceeds any array length, and `hasMore` will be `false`.

**Rationale**: This minimizes code changes. `AiChatView` already uses `maxLines` for slicing. With `Infinity`, the existing logic naturally loads everything without modification.

## Risks / Trade-offs

- **[Performance for very large chats]** → If an AI chat conversation has thousands of messages, loading all at once could be slow. Mitigation: AI chat exchanges are typically bounded in size (a few dozen messages). For genuinely extreme cases, the existing progressive load is available by switching views.
- **[Increased memory usage]** → All chat content is held in browser memory. Mitigation: This is already the case after users click "Show more" enough times — we're just skipping the clicks.
