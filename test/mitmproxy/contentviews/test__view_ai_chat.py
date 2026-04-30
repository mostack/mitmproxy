import json

import pytest

from mitmproxy.contentviews import Metadata
from mitmproxy.contentviews._view_ai_chat import ai_chat
from mitmproxy.http import Request, Response


def _make_metadata_request(
    path: str = "/v1/chat/completions",
    content_type: str = "application/json",
) -> Metadata:
    req = Request.make("POST", f"https://api.openai.com{path}")
    return Metadata(content_type=content_type, http_message=req)


def _make_metadata_response(content_type: str = "application/json") -> Metadata:
    body = b"{}"
    resp = Response.make(200, body, {"Content-Type": content_type})
    return Metadata(content_type=content_type, http_message=resp)


class TestRenderPriorityOpenAIRequest:
    def test_standard_gpt4(self):
        data = json.dumps(
            {"messages": [{"role": "user", "content": "hi"}], "model": "gpt-4o"}
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )

    def test_gpt35(self):
        data = json.dumps(
            {
                "messages": [{"role": "user", "content": "hi"}],
                "model": "gpt-3.5-turbo",
            }
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )

    def test_o1_model(self):
        data = json.dumps(
            {"messages": [{"role": "user", "content": "hi"}], "model": "o1-preview"}
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )

    def test_o3_model(self):
        data = json.dumps(
            {"messages": [{"role": "user", "content": "hi"}], "model": "o3-mini"}
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )

    def test_ft_model(self):
        data = json.dumps(
            {
                "messages": [{"role": "user", "content": "hi"}],
                "model": "ft:gpt-4o:my-org:custom:id",
            }
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )

    def test_unknown_model_with_path(self):
        data = json.dumps(
            {
                "messages": [{"role": "user", "content": "hi"}],
                "model": "my-custom-model",
            }
        ).encode()
        meta = _make_metadata_request()
        assert ai_chat.render_priority(data, meta) == 3

    def test_no_messages_key(self):
        data = json.dumps({"model": "gpt-4o"}).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 0
        )

    def test_no_model_key(self):
        data = json.dumps(
            {"messages": [{"role": "user", "content": "hi"}]}
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 0
        )


class TestRenderPriorityAnthropicRequest:
    def test_standard_claude(self):
        data = json.dumps(
            {
                "messages": [{"role": "user", "content": "hi"}],
                "model": "claude-3-opus-20240229",
                "system": "You are helpful",
            }
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )

    def test_claude_without_system(self):
        data = json.dumps(
            {
                "messages": [{"role": "user", "content": "hi"}],
                "model": "claude-3-sonnet",
            }
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )


class TestRenderPriorityOpenAIResponse:
    def test_standard_response(self):
        data = json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Hello!",
                        },
                        "finish_reason": "stop",
                    }
                ],
                "model": "gpt-4o",
            }
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )

    def test_empty_choices(self):
        data = json.dumps({"choices": [], "model": "gpt-4o"}).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 0
        )


class TestRenderPriorityAnthropicResponse:
    def test_standard_response(self):
        data = json.dumps(
            {
                "content": [{"type": "text", "text": "Hello!"}],
                "model": "claude-3-opus",
                "role": "assistant",
            }
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 3
        )


class TestRenderPriorityStreaming:
    def test_openai_sse(self):
        data = (
            b'data: {"id":"1","choices":[{"delta":{"content":"Hello"},'
            b'"index":0}]}\n\n'
            b'data: {"id":"1","choices":[{"delta":{"content":" world"},'
            b'"index":0}]}\n\n'
            b"data: [DONE]\n\n"
        )
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="text/event-stream")
            )
            == 3
        )

    def test_anthropic_sse(self):
        data = (
            b'event: message_start\n'
            b'data: {"type":"message_start","message":'
            b'{"model":"claude-3-opus"}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","delta":'
            b'{"type":"text_delta","text":"Hello"}}\n\n'
        )
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="text/event-stream")
            )
            == 3
        )


class TestRenderPriorityEdgeCases:
    def test_empty_data(self):
        assert ai_chat.render_priority(b"", Metadata()) == 0

    def test_invalid_json(self):
        assert (
            ai_chat.render_priority(
                b"not json at all",
                Metadata(content_type="application/json"),
            )
            == 0
        )

    def test_non_chat_json(self):
        data = json.dumps({"foo": "bar", "baz": [1, 2, 3]}).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 0
        )

    def test_non_json_content_type(self):
        data = json.dumps(
            {"messages": [], "model": "gpt-4o"}
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="text/html")
            )
            == 0
        )

    def test_embeddings_api(self):
        data = json.dumps(
            {"input": "hello", "model": "text-embedding-ada-002"}
        ).encode()
        assert (
            ai_chat.render_priority(
                data, Metadata(content_type="application/json")
            )
            == 0
        )


# ── Prettify tests ─────────────────────────────────────────────────────


class TestPrettifyOpenAIRequest:
    def test_multiturn(self):
        data = json.dumps(
            {
                "messages": [
                    {"role": "system", "content": "Be helpful."},
                    {"role": "user", "content": "What is 2+2?"},
                    {"role": "assistant", "content": "4"},
                    {"role": "user", "content": "And 3+3?"},
                ],
                "model": "gpt-4o",
                "temperature": 0.7,
            }
        ).encode()
        meta = _make_metadata_request()
        result = ai_chat.prettify(data, meta)
        assert "Provider: OpenAI" in result
        assert "Model: gpt-4o" in result
        assert "temperature=0.7" in result
        assert "[System]" in result
        assert "Be helpful." in result
        assert "[User]" in result
        assert "What is 2+2?" in result
        assert "[Assistant]" in result

    def test_multimodal(self):
        data = json.dumps(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Describe this"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": "https://example.com/img.png"
                                },
                            },
                        ],
                    }
                ],
                "model": "gpt-4o",
            }
        ).encode()
        meta = _make_metadata_request()
        result = ai_chat.prettify(data, meta)
        assert "Describe this" in result
        assert "[Image URL]" in result


class TestPrettifyOpenAIRequestWithToolRole:
    def test_tool_message_with_tool_call_id(self):
        data = json.dumps(
            {
                "messages": [
                    {"role": "user", "content": "What's the weather?"},
                    {
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [
                            {
                                "id": "call_abc",
                                "type": "function",
                                "function": {
                                    "name": "get_weather",
                                    "arguments": '{"location": "Tokyo"}',
                                },
                            }
                        ],
                    },
                    {
                        "role": "tool",
                        "tool_call_id": "call_abc",
                        "content": '{"temp": 22, "condition": "sunny"}',
                    },
                ],
                "model": "gpt-4o",
            }
        ).encode()
        meta = _make_metadata_request()
        result = ai_chat.prettify(data, meta)
        assert "[Tool]" in result
        assert "tool_call_id: call_abc" in result
        assert "sunny" in result


class TestPrettifyAnthropicRequest:
    def test_with_system(self):
        data = json.dumps(
            {
                "system": "You are a helpful assistant.",
                "messages": [
                    {"role": "user", "content": "Hello Claude"}
                ],
                "model": "claude-3-opus-20240229",
                "max_tokens": 1024,
            }
        ).encode()
        meta = _make_metadata_request()
        result = ai_chat.prettify(data, meta)
        assert "Provider: Anthropic" in result
        assert "Model: claude-3-opus-20240229" in result
        assert "[System]" in result
        assert "You are a helpful assistant." in result
        assert "[User]" in result
        assert "Hello Claude" in result
        assert "max_tokens=1024" in result


class TestPrettifyOpenAIResponse:
    def test_standard(self):
        data = json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "The answer is 4!",
                        },
                        "finish_reason": "stop",
                    }
                ],
                "model": "gpt-4o",
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "total_tokens": 15,
                },
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "Provider: OpenAI" in result
        assert "Model: gpt-4o" in result
        assert "Prompt: 10" in result
        assert "Completion: 5" in result
        assert "Total: 15" in result
        assert "[Assistant]" in result
        assert "The answer is 4!" in result
        assert "Stop Reason: stop" in result

    def test_single_tool_call(self):
        data = json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_abc",
                                    "type": "function",
                                    "function": {
                                        "name": "get_weather",
                                        "arguments": '{"location": "Tokyo"}',
                                    },
                                }
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "model": "gpt-4o",
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "── Tool Use: get_weather ──" in result
        assert '"location": "Tokyo"' in result
        assert "Stop Reason: tool_calls" in result

    def test_multiple_tool_calls(self):
        data = json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "get_weather",
                                        "arguments": '{"location": "Tokyo"}',
                                    },
                                },
                                {
                                    "id": "call_2",
                                    "type": "function",
                                    "function": {
                                        "name": "get_forecast",
                                        "arguments": '{"location": "Tokyo", "days": 5}',
                                    },
                                },
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "model": "gpt-4o",
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "── Tool Use: get_weather ──" in result
        assert "── Tool Use: get_forecast ──" in result
        assert '"location": "Tokyo"' in result
        assert '"days": 5' in result

    def test_tool_call_with_text_content(self):
        data = json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Let me check the weather.",
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "get_weather",
                                        "arguments": '{"location": "NYC"}',
                                    },
                                }
                            ],
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
                "model": "gpt-4o",
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "Let me check the weather." in result
        assert "── Tool Use: get_weather ──" in result

    def test_legacy_function_call(self):
        data = json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "function_call": {
                                "name": "get_weather",
                                "arguments": '{"city": "NYC"}',
                            },
                        },
                        "finish_reason": "function_call",
                    }
                ],
                "model": "gpt-4",
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "── Tool Use: get_weather ──" in result
        assert '"city": "NYC"' in result

    def test_refusal(self):
        data = json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "",
                            "refusal": "I cannot assist with that.",
                        },
                        "finish_reason": "stop",
                    }
                ],
                "model": "gpt-4o",
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "[Refusal] I cannot assist with that." in result

    def test_streaming(self):
        data = (
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"content":"Hello "},"index":0}]}\n\n'
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"content":"world!"},"index":0}]}\n\n'
            b"data: [DONE]\n\n"
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "Provider: OpenAI" in result
        assert "Model: gpt-4o" in result
        assert "[Streamed]" in result
        assert "Hello world!" in result

    def test_streaming_with_tool_calls(self):
        data = (
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"role":"assistant","content":null,'
            b'"tool_calls":[{"index":0,"id":"call_abc",'
            b'"function":{"name":"get_weather","arguments":""},'
            b'"type":"function"}]},"index":0}]}\n\n'
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"tool_calls":[{"index":0,'
            b'"function":{"arguments":"{\\"loc"}}]},'
            b'"index":0}]}\n\n'
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"tool_calls":[{"index":0,'
            b'"function":{"arguments":"ation\\": \\"Tokyo\\"}"}}]},'
            b'"index":0}]}\n\n'
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{},"finish_reason":"tool_calls","index":0}]}\n\n'
            b"data: [DONE]\n\n"
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "── Tool Use: get_weather ──" in result
        assert '"location": "Tokyo"' in result
        assert "Stop Reason: tool_calls" in result

    def test_streaming_multiple_tool_calls(self):
        data = (
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"role":"assistant",'
            b'"tool_calls":[{"index":0,"id":"call_1",'
            b'"function":{"name":"get_weather","arguments":""},'
            b'"type":"function"},{"index":1,"id":"call_2",'
            b'"function":{"name":"get_forecast","arguments":""},'
            b'"type":"function"}]},"index":0}]}\n\n'
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"tool_calls":[{"index":0,'
            b'"function":{"arguments":"{\\"location\\": \\"NYC\\"}"}},'
            b'{"index":1,"function":{"arguments":"{\\"city\\": \\"NYC\\"}"}}]},'
            b'"index":0}]}\n\n'
            b"data: [DONE]\n\n"
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "── Tool Use: get_weather ──" in result
        assert "── Tool Use: get_forecast ──" in result
        assert '"location": "NYC"' in result
        assert '"city": "NYC"' in result

    def test_streaming_text_with_tool_calls(self):
        data = (
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"content":"Let me check."},"index":0}]}\n\n'
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"tool_calls":[{"index":0,"id":"call_1",'
            b'"function":{"name":"read_file","arguments":""},'
            b'"type":"function"}]},"index":0}]}\n\n'
            b'data: {"id":"1","model":"gpt-4o","choices":'
            b'[{"delta":{"tool_calls":[{"index":0,'
            b'"function":{"arguments":"{\\"path\\": \\"/tmp\\"}"}}]},'
            b'"index":0}]}\n\n'
            b"data: [DONE]\n\n"
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "Let me check." in result
        assert "── Tool Use: read_file ──" in result
        assert '"path": "/tmp"' in result


class TestPrettifyAnthropicResponse:
    def test_standard(self):
        data = json.dumps(
            {
                "content": [
                    {"type": "text", "text": "Hello! How can I help?"}
                ],
                "model": "claude-3-opus",
                "role": "assistant",
                "usage": {"input_tokens": 8, "output_tokens": 10},
                "stop_reason": "end_turn",
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "Provider: Anthropic" in result
        assert "Model: claude-3-opus" in result
        assert "Input: 8" in result
        assert "Output: 10" in result
        assert "Hello! How can I help?" in result
        assert "end_turn" in result

    def test_standard_with_thinking(self):
        data = json.dumps(
            {
                "content": [
                    {
                        "type": "thinking",
                        "thinking": "Let me reason about this.",
                    },
                    {"type": "text", "text": "The answer is 42."},
                ],
                "model": "claude-3-opus",
                "role": "assistant",
                "usage": {"input_tokens": 10, "output_tokens": 20},
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "── Thinking ──" in result
        assert "Let me reason about this." in result
        assert "The answer is 42." in result

    def test_standard_with_tool_use(self):
        data = json.dumps(
            {
                "content": [
                    {"type": "text", "text": "Let me check."},
                    {
                        "type": "tool_use",
                        "id": "call_abc",
                        "name": "Read",
                        "input": {"file_path": "/test.py"},
                    },
                ],
                "model": "claude-3-opus",
                "role": "assistant",
            }
        ).encode()
        meta = _make_metadata_response()
        result = ai_chat.prettify(data, meta)
        assert "── Tool Use: Read ──" in result
        assert '"file_path": "/test.py"' in result
        assert "Let me check." in result

    def test_streaming(self):
        data = (
            b'event: message_start\n'
            b'data: {"type":"message_start","message":'
            b'{"model":"claude-3-opus","usage":{"input_tokens":10}}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","delta":'
            b'{"type":"text_delta","text":"Hi!"}}\n\n'
            b'event: message_delta\n'
            b'data: {"type":"message_delta","usage":'
            b'{"output_tokens":5}}\n\n'
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "Provider: Anthropic" in result
        assert "Model: claude-3-opus" in result
        assert "[Streamed]" in result
        assert "Hi!" in result
        assert "Input: 10" in result
        assert "Output: 5" in result

    def test_streaming_with_thinking(self):
        data = (
            b'event: message_start\n'
            b'data: {"type":"message_start","message":'
            b'{"model":"claude-3-opus","usage":{"input_tokens":10}}}\n\n'
            b'event: content_block_start\n'
            b'data: {"type":"content_block_start","index":0,'
            b'"content_block":{"type":"thinking","thinking":""}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","index":0,'
            b'"delta":{"type":"thinking_delta","thinking":"Let me think"}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","index":0,'
            b'"delta":{"type":"thinking_delta","thinking":" carefully."}}\n\n'
            b'event: content_block_stop\n'
            b'data: {"type":"content_block_stop","index":0}\n\n'
            b'event: content_block_start\n'
            b'data: {"type":"content_block_start","index":1,'
            b'"content_block":{"type":"text","text":""}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","index":1,'
            b'"delta":{"type":"text_delta","text":"The answer."}}\n\n'
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "── Thinking ──" in result
        assert "Let me think carefully." in result
        assert "The answer." in result

    def test_streaming_with_tool_use(self):
        data = (
            b'event: message_start\n'
            b'data: {"type":"message_start","message":'
            b'{"model":"claude-3-opus","usage":{"input_tokens":10}}}\n\n'
            b'event: content_block_start\n'
            b'data: {"type":"content_block_start","index":0,'
            b'"content_block":{"type":"text","text":""}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","index":0,'
            b'"delta":{"type":"text_delta","text":"Checking now."}}\n\n'
            b'event: content_block_stop\n'
            b'data: {"type":"content_block_stop","index":0}\n\n'
            b'event: content_block_start\n'
            b'data: {"type":"content_block_start","index":1,'
            b'"content_block":{"type":"tool_use",'
            b'"id":"call_123","name":"Read","input":{}}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","index":1,'
            b'"delta":{"type":"input_json_delta",'
            b'"partial_json":"{\\"file_path\\": \\"/test.py\\"}"}}\n\n'
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "── Tool Use: Read ──" in result
        assert '"file_path": "/test.py"' in result
        assert "Checking now." in result

    def test_streaming_mixed_blocks(self):
        data = (
            b'event: message_start\n'
            b'data: {"type":"message_start","message":'
            b'{"model":"claude-3-opus"}}\n\n'
            b'event: content_block_start\n'
            b'data: {"type":"content_block_start","index":0,'
            b'"content_block":{"type":"thinking","thinking":""}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","index":0,'
            b'"delta":{"type":"thinking_delta","thinking":"Reasoning."}}\n\n'
            b'event: content_block_stop\n'
            b'data: {"type":"content_block_stop","index":0}\n\n'
            b'event: content_block_start\n'
            b'data: {"type":"content_block_start","index":1,'
            b'"content_block":{"type":"text","text":""}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","index":1,'
            b'"delta":{"type":"text_delta","text":"See above."}}\n\n'
            b'event: content_block_stop\n'
            b'data: {"type":"content_block_stop","index":1}\n\n'
            b'event: content_block_start\n'
            b'data: {"type":"content_block_start","index":2,'
            b'"content_block":{"type":"tool_use",'
            b'"id":"call_456","name":"Grep","input":{}}}\n\n'
            b'event: content_block_delta\n'
            b'data: {"type":"content_block_delta","index":2,'
            b'"delta":{"type":"input_json_delta",'
            b'"partial_json":"{\\"pattern\\": \\"TODO\\"}"}}\n\n'
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "── Thinking ──" in result
        assert "Reasoning." in result
        assert "See above." in result
        assert "── Tool Use: Grep ──" in result
        assert '"pattern": "TODO"' in result

    def test_streaming_empty_tool_input(self):
        data = (
            b'event: message_start\n'
            b'data: {"type":"message_start","message":'
            b'{"model":"claude-3-opus"}}\n\n'
            b'event: content_block_start\n'
            b'data: {"type":"content_block_start","index":0,'
            b'"content_block":{"type":"tool_use",'
            b'"id":"call_789","name":"ListFiles","input":{}}}\n\n'
        )
        meta = _make_metadata_response(content_type="text/event-stream")
        result = ai_chat.prettify(data, meta)
        assert "── Tool Use: ListFiles ──" in result


class TestPrettifyErrors:
    def test_invalid_json(self):
        with pytest.raises(ValueError):
            ai_chat.prettify(
                b"not json", Metadata(content_type="application/json")
            )

    def test_non_chat_json(self):
        with pytest.raises(ValueError):
            ai_chat.prettify(
                b'{"foo": "bar"}',
                Metadata(content_type="application/json"),
            )
