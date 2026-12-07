from app.agents.base import StructuredAgent
from app.schemas.engineering import Findings


class BugDetectionAgent(StructuredAgent):
    role, schema = "bug_detection", Findings
