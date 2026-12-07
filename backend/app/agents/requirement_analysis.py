from app.agents.base import StructuredAgent
from app.schemas.engineering import Requirements


class RequirementAgent(StructuredAgent):
    role, schema = "requirements", Requirements
