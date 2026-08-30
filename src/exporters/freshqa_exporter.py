import json
import os

class FreshQAExporter:
    def __init__(self, filename="results/freshqa_submission.jsonl"):
        self.filename = filename
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        
    def append_result(self, task_id: str, model_answer: str, citations: list = None):
        # FreshQA usually maps {id, answer, evidence}
        payload = {
            "id": task_id,
            "answer": str(model_answer),
            "evidence": citations if citations else []
        }
        with open(self.filename, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")
