"""Language-model providers. Each one takes (system, user, schema) and returns the parsed JSON answer.

The model name is always given by the caller and recorded with the grade: changing the model changes the grader.
"""
import json
from typing import Protocol


class Provider(Protocol):
    name: str
    model: str

    def complete(self, system: str, user: str, schema: dict) -> dict: ...


class OpenAIProvider:
    name = "openai"

    def __init__(self, model: str, client=None):
        if client is None:
            from openai import OpenAI       # reads OPENAI_API_KEY
            client = OpenAI()
        self.model, self.client = model, client

    def complete(self, system, user, schema):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_schema", "json_schema": {"name": "grade", "strict": True, "schema": schema}},
        )
        choice = response.choices[0]
        if choice.finish_reason != "stop":
            raise RuntimeError(f"incomplete answer from {self.model}: finish_reason={choice.finish_reason}")
        return json.loads(choice.message.content)


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str, max_tokens: int, client=None):
        if client is None:
            from anthropic import Anthropic  # reads ANTHROPIC_API_KEY
            client = Anthropic()
        self.model, self.max_tokens, self.client = model, max_tokens, client

    def complete(self, system, user, schema):
        response = self.client.messages.create(
            model=self.model, max_tokens=self.max_tokens, system=system,
            messages=[{"role": "user", "content": user}],
            tools=[{"name": "grade", "description": "Record the grade for each criterion.", "input_schema": schema}],
            tool_choice={"type": "tool", "name": "grade"},
        )
        if response.stop_reason != "tool_use":
            raise RuntimeError(f"incomplete answer from {self.model}: stop_reason={response.stop_reason}")
        return next(block.input for block in response.content if block.type == "tool_use")
