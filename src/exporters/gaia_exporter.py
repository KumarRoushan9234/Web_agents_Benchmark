import json
import os

class GaiaExporter:
    def __init__(self, filename="results/gaia_submission.jsonl"):
        self.filename = filename
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        
    def append_result(self, task_id: str, model_answer: str):
        # HuggingFace requires a very specific JSONL format for the GAIA leaderboard
        payload = {
            "task_id": task_id,
            "model_answer": str(model_answer)
        }
        with open(self.filename, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")
