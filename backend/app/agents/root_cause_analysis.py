from app.agents.base import StructuredAgent
from app.schemas.engineering import RootCause


class RootCauseAgent(StructuredAgent):
    role, schema = "root_cause", RootCause
