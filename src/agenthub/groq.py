"""Groq Chat Completions transport for one AgentHub run."""

import json
from collections.abc import Sequence
from typing import cast

from openai import (
    APIError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionAssistantMessageParam,
    ChatCompletionFunctionToolParam,
    ChatCompletionMessage,
    ChatCompletionMessageFunctionToolCall,
    ChatCompletionMessageParam,
)
from openai.types.chat.chat_completion import Choice

from agenthub.single_agent import (
    TOOL_NAME,
    UNABLE_TO_ANSWER,
    AgentError,
    ModelTurn,
    ToolCall,
    ToolResult,
)

BASE_URL = "https://api.groq.com/openai/v1"
MODEL = "openai/gpt-oss-20b"
TIMEOUT_SECONDS = 20.0
MAX_OUTPUT_TOKENS = 1024

AGENT_INSTRUCTIONS = (
    "Answer the user's request. Use lookup_topic for information from the AgentHub catalog "
    "and ground your answer in its result. Request at most one lookup per turn. "
    "If the lookup fails, use the feedback to correct your request when possible. "
    f"If you cannot answer, respond with only {UNABLE_TO_ANSWER}."
)
_STRUCTURED_INSTRUCTIONS = (
    "Use lookup_topic to find an entry in the AgentHub catalog that answers the user's request. "
    "Request at most one lookup per turn. Use any tool feedback to correct errors. "
    "For your final response, return exactly one JSON object with status and evidence_ref. "
    'If a successful lookup answers the request, return {"status":"answered",'
    '"evidence_ref":"<evidence_ref from the successful tool result>"}. '
    'Otherwise return {"status":"insufficient_evidence","evidence_ref":null}. '
    "Use only references supplied by successful tool results. Return no answer text, extra keys, "
    "Markdown fences, or surrounding prose."
)
LOOKUP_TOOL: ChatCompletionFunctionToolParam = {
    "type": "function",
    "function": {
        "name": TOOL_NAME,
        "description": "Look up a topic in the public AgentHub catalog.",
        "parameters": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "AgentHub catalog topic"}
            },
            "required": ["topic"],
            "additionalProperties": False,
        },
    },
}
_UNUSABLE_RESPONSE = "Groq returned an unusable response."


class GroqTurn:
    """Keep provider-format history in memory for exactly one run."""

    def __init__(
        self, client: OpenAI, request: str, *, structured: bool = False
    ) -> None:
        self._client = client
        self._structured = structured
        self._history: list[ChatCompletionMessageParam] = [
            {
                "role": "system",
                "content": _STRUCTURED_INSTRUCTIONS
                if structured
                else AGENT_INSTRUCTIONS,
            },
            {"role": "user", "content": request},
        ]
        self._call_ids: set[str] = set()

    def __call__(self, feedback: list[ToolResult]) -> ModelTurn:
        for result in feedback:
            content = {"status": result.status, "detail": result.detail}
            if self._structured and result.status == "ok":
                content["evidence_ref"] = result.call_id
            self._history.append(
                {
                    "role": "tool",
                    "tool_call_id": result.call_id,
                    "content": json.dumps(content),
                }
            )

        try:
            response = self._client.chat.completions.create(
                model=MODEL,
                messages=self._history,
                tools=[LOOKUP_TOOL],
                max_completion_tokens=MAX_OUTPUT_TOKENS,
                reasoning_effort="low",
                extra_body={"include_reasoning": False},
            )
        except APITimeoutError:
            raise AgentError("Groq request timed out.") from None
        except AuthenticationError:
            raise AgentError("Groq rejected GROQ_API_KEY.") from None
        except RateLimitError:
            raise AgentError("Groq request failed: rate limit reached.") from None
        except APIError as error:
            if error.code == "tool_use_failed":
                raise AgentError("Groq rejected a generated tool call.") from None
            raise AgentError("Groq request failed.") from None
        except ValueError:
            raise AgentError(_UNUSABLE_RESPONSE) from None

        return self._read_turn(response)

    def _read_turn(self, response: object) -> ModelTurn:
        if not isinstance(response, ChatCompletion):
            raise AgentError(_UNUSABLE_RESPONSE)
        payload: object = getattr(response, "choices", None)
        if not isinstance(payload, list):
            raise AgentError(_UNUSABLE_RESPONSE)
        choices = cast(Sequence[object], payload)
        if len(choices) != 1 or not isinstance(choice := choices[0], Choice):
            raise AgentError(_UNUSABLE_RESPONSE)
        finish_reason: object = getattr(choice, "finish_reason", None)
        if finish_reason == "content_filter":
            return ModelTurn(refused=True)
        message: object = getattr(choice, "message", None)
        if finish_reason not in ("stop", "tool_calls") or not isinstance(
            message, ChatCompletionMessage
        ):
            raise AgentError(_UNUSABLE_RESPONSE)

        text: object = getattr(message, "content", None)
        refusal: object = getattr(message, "refusal", None)
        raw_calls: object = getattr(message, "tool_calls", None)
        if text is not None and not isinstance(text, str):
            raise AgentError(_UNUSABLE_RESPONSE)
        if raw_calls is not None and not isinstance(raw_calls, list):
            raise AgentError(_UNUSABLE_RESPONSE)
        if raw_calls:
            return self._read_tool_calls(cast(Sequence[object], raw_calls), text)
        if finish_reason == "tool_calls":
            raise AgentError(_UNUSABLE_RESPONSE)
        return ModelTurn(text=text or "", refused=bool(refusal))

    def _read_tool_calls(
        self, raw_calls: Sequence[object], text: str | None
    ) -> ModelTurn:
        assistant: ChatCompletionAssistantMessageParam = {
            "role": "assistant",
            "content": text,
        }
        calls: list[ToolCall] = []
        for call in raw_calls:
            if not isinstance(call, ChatCompletionMessageFunctionToolCall):
                raise AgentError(_UNUSABLE_RESPONSE)
            call_id: object = getattr(call, "id", None)
            function: object = getattr(call, "function", None)
            name: object = getattr(function, "name", None)
            arguments: object = getattr(function, "arguments", None)
            if (
                not isinstance(call_id, str)
                or not call_id.strip()
                or call_id in self._call_ids
                or not isinstance(name, str)
                or not isinstance(arguments, str)
            ):
                raise AgentError(_UNUSABLE_RESPONSE)
            self._call_ids.add(call_id)
            calls.append(ToolCall(call_id, name, arguments))

        assistant["tool_calls"] = [
            {
                "id": call.call_id,
                "type": "function",
                "function": {"name": call.name, "arguments": call.arguments},
            }
            for call in calls
        ]
        self._history.append(assistant)
        return ModelTurn(calls=tuple(calls))
