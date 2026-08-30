import json
import os

class SimpleQAExporter:
    def __init__(self, filename="results/simpleqa_submission.jsonl"):
        self.filename = filename
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        
    def append_result(self, task_id: str, model_answer: str):
        # Standard JSONL mapping {id, answer}
        payload = {
            "id": task_id,
            "answer": str(model_answer)
        }
        with open(self.filename, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")
