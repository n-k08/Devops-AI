from pydantic import BaseModel


class MockGateway:
    """Explicit fixture-only test provider. Never selected by production settings."""

    def __init__(self, fixtures: dict[str, list[dict]]):
        self.fixtures, self.calls, self.usage = fixtures, {}, []

    def invoke(self, system: str, context: dict, output: type[BaseModel]):
        role = context["agent_role"]
        index = self.calls.get(role, 0)
        self.calls[role] = index + 1
        values = self.fixtures[role]
        return output.model_validate(values[min(index, len(values) - 1)])
