from app.agents.base import StructuredAgent
from app.schemas.engineering import Repair


class CodeRepairAgent(StructuredAgent):
    role, schema = "code_repair", Repair
