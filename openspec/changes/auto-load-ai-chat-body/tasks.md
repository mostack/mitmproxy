## 1. HttpMessage.tsx — Conditional maxLines for AI Chat

- [x] 1.1 In `web/src/js/components/contentviews/HttpMessage.tsx`, modify `maxLines` initialization: when the current content view name is "AI Chat", set `maxLines` to `Infinity` instead of `content_view_lines_cutoff`
- [x] 1.2 Ensure `showMore` is a no-op when `maxLines` is already `Infinity` (or the "Show more" button won't render since content won't exceed the limit)

## 2. AiChatView.tsx — Remove slicing for unlimited content

- [x] 2.1 In `web/src/js/components/contentviews/AiChatView.tsx`, verify that `messages.slice(0, maxLines)` handles `Infinity` correctly (it does — `Infinity` exceeds any array length, so all messages are included)
- [x] 2.2 Verify that `hasMore = messages.length > maxLines` evaluates to `false` when `maxLines` is `Infinity`, hiding the "Show more" button

## 3. Messages.tsx — WebSocket/TCP/UDP AI Chat full load

- [x] 3.1 In `web/src/js/components/FlowView/Messages.tsx`, when the content view is "AI Chat", set `maxLines` to `Infinity` so all messages load without the shared line budget restriction

## 4. Verification

- [x] 4.1 Verify that switching from "AI Chat" to another view restores normal truncation behavior
- [x] 4.2 Verify that non-AI-Chat views are unaffected by the change
