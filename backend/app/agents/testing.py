from app.agents.base import StructuredAgent
from app.schemas.engineering import RegressionTests


class TestingAgent(StructuredAgent):
    role, schema = "testing", RegressionTests
