import json
import os

class FramesExporter:
    def __init__(self, filename="results/frames_submission.jsonl"):
        self.filename = filename
        os.makedirs(os.path.dirname(self.filename), exist_ok=True)
        
    def append_result(self, task_id: str, model_answer: str, citations: list):
        # FRAMES expects the answer and the sources clearly separated
        payload = {
            "id": task_id,
            "answer": str(model_answer),
            "supporting_urls": citations
        }
        with open(self.filename, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")
