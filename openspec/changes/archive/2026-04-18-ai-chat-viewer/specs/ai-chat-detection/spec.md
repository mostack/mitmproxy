## ADDED Requirements

### Requirement: Detect OpenAI Chat Completions requests by body structure
The system SHALL identify OpenAI Chat Completions API requests by inspecting the JSON request body. Detection MUST be based on the presence of a `"messages"` array containing objects with `"role"` and `"content"` fields, combined with a `"model"` field. The system SHALL NOT rely solely on the request URL or domain name for detection.

#### Scenario: Standard OpenAI request detection
- **WHEN** an HTTP request has content-type `application/json` and the body contains a `"messages"` array with role/content objects AND a `"model"` field with value matching `gpt-*`, `o1-*`, `o3-*`, `o4-*`, or `chatgpt-*`
- **THEN** the system SHALL identify it as an OpenAI Chat Completions request

#### Scenario: OpenAI request with unknown model name
- **WHEN** an HTTP request body contains a `"messages"` array with objects having `"role"` in `["system", "user", "assistant", "tool", "function", "developer"]` AND a top-level `"model"` field, but the model name does not match known OpenAI patterns
- **THEN** the system SHALL identify it as an OpenAI Chat Completions request if the request URL path contains `/chat/completions`

#### Scenario: Non-chat OpenAI endpoint
- **WHEN** an HTTP request body does not contain a `"messages"` array (e.g., embeddings, moderations API)
- **THEN** the system SHALL NOT identify it as a chat API request

### Requirement: Detect Anthropic Messages API requests by body structure
The system SHALL identify Anthropic Messages API requests by inspecting the JSON request body. Anthropic requests have a distinct structure with a top-level `"system"` field (string or array) separate from the `"messages"` array.

#### Scenario: Standard Anthropic request detection
- **WHEN** an HTTP request has content-type `application/json` and the body contains a `"messages"` array AND a top-level `"system"` field AND a `"model"` field matching `claude-*`
- **THEN** the system SHALL identify it as an Anthropic Messages API request

#### Scenario: Anthropic request without system field
- **WHEN** an HTTP request body contains a `"messages"` array where message roles are only `"user"` and `"assistant"` (no `"system"` role in messages) AND the `"model"` field matches `claude-*`
- **THEN** the system SHALL identify it as an Anthropic Messages API request

#### Scenario: Distinguishing Anthropic from OpenAI
- **WHEN** a request body has both a `"messages"` array and a top-level `"system"` field
- **THEN** the system SHALL classify it as Anthropic (since OpenAI puts system messages inside the messages array)

### Requirement: Detect OpenAI Chat Completions responses
The system SHALL identify OpenAI Chat Completions API responses by inspecting the JSON response body.

#### Scenario: Non-streaming OpenAI response detection
- **WHEN** an HTTP response body contains a `"choices"` array with objects having `"message"` fields (containing `"role"` and `"content"`), AND a top-level `"model"` field
- **THEN** the system SHALL identify it as an OpenAI Chat Completions response

#### Scenario: Streaming OpenAI response detection
- **WHEN** an HTTP response has content-type `text/event-stream` and the body contains SSE lines with `data:` followed by JSON containing `"choices"` array with `"delta"` objects
- **THEN** the system SHALL identify it as an OpenAI streaming response and concatenate all `delta.content` fragments into a complete message

### Requirement: Detect Anthropic Messages API responses
The system SHALL identify Anthropic Messages API responses by inspecting the JSON response body.

#### Scenario: Non-streaming Anthropic response detection
- **WHEN** an HTTP response body contains a `"content"` array with typed blocks (e.g., `{"type": "text", "text": "..."}`) AND `"model"` matching `claude-*` AND `"role": "assistant"` at the top level
- **THEN** the system SHALL identify it as an Anthropic Messages API response

#### Scenario: Streaming Anthropic response detection
- **WHEN** an HTTP response has content-type `text/event-stream` and the body contains SSE lines with `event:` and `data:` fields where events include `content_block_delta` with `"delta"` objects containing `"text"` fields
- **THEN** the system SHALL identify it as an Anthropic streaming response and concatenate all text deltas into a complete message

### Requirement: Graceful fallback on unrecognized formats
The system SHALL fall back to the default JSON contentview when the JSON body does not match any known AI chat API format.

#### Scenario: Unrecognized JSON format
- **WHEN** an HTTP request/response has content-type `application/json` but the body structure does not match OpenAI or Anthropic chat API patterns
- **THEN** the system SHALL return a priority of 0, allowing the default JSON contentview to handle it

#### Scenario: Malformed or invalid JSON
- **WHEN** the HTTP body cannot be parsed as valid JSON
- **THEN** the system SHALL return a priority of 0 without raising an exception
