from pathlib import Path


class StructuredAgent:
    role: str
    schema: type

    def run(self, gateway, context):
        instructions = (
            Path(__file__).parents[1] / "llm" / "prompts" / f"{self.role}.txt"
        ).read_text()
        return gateway.invoke(
            instructions, {**context, "agent_role": self.role}, self.schema
        ).model_dump(mode="json")
