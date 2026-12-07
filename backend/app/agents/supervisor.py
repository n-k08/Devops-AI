class SupervisorAgent:
    def run(self, task):
        return {
            "task_type": task.type,
            "max_attempts": min(task.max_attempts, 3),
            "analysis_only": task.autonomy == "analysis_only"
            or task.type in ("review", "explanation"),
            "approval_required": True,
        }
