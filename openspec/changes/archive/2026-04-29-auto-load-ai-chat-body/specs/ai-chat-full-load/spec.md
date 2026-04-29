## ADDED Requirements

### Requirement: AI Chat content SHALL load completely without truncation
When the active content view is "AI Chat", the system SHALL request all content lines from the backend in a single request, bypassing the standard `content_view_lines_cutoff` limit. The `maxLines` parameter SHALL be set to `Infinity` when the view name is "AI Chat".

#### Scenario: AI Chat view selected for HTTP body
- **WHEN** a user selects a flow with AI chat content and the content view is "AI Chat"
- **THEN** the frontend SHALL request content without a line limit and display all chat messages without a "Show more" button

#### Scenario: Switching from another view to AI Chat
- **WHEN** a user switches the content view from any other view to "AI Chat"
- **THEN** the content SHALL be re-fetched without a line limit and all messages SHALL be displayed

#### Scenario: AI Chat view for WebSocket messages
- **WHEN** AI chat content is displayed in the WebSocket/TCP/UDP messages view
- **THEN** all messages SHALL be loaded and displayed without truncation

### Requirement: Non-AI-Chat content views SHALL retain existing truncation behavior
The standard progressive loading with "Show more" SHALL remain unchanged for all content views other than "AI Chat".

#### Scenario: JSON view selected
- **WHEN** a user views content with the "JSON" or "Raw" or any non-AI-Chat view selected
- **THEN** the content SHALL be truncated at `content_view_lines_cutoff` and a "Show more" button SHALL appear when content exceeds the limit

#### Scenario: Auto view with non-chat content
- **WHEN** the "Auto" view is selected and the content is not detected as AI chat
- **THEN** the standard line truncation and progressive loading SHALL apply
