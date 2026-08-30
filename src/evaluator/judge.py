import os
import requests
import json
from src.config.prompts import JUDGE_SYSTEM_PROMPT

class LLMJudge:
    def __init__(self):
        self.api_key = os.getenv("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY not found in environment")
        self.model = "google/gemini-2.5-flash"
        self.endpoint = "https://openrouter.ai/api/v1/chat/completions"

    def evaluate(self, query: str, ground_truth: str, agent_output: str, agent_citations: list) -> dict:
        user_prompt = f"""
USER QUERY:
{query}

GROUND TRUTH ANSWER:
{ground_truth}

AGENT FINAL OUTPUT:
{agent_output}

AGENT CITATIONS:
{json.dumps(agent_citations, indent=2)}
"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ],
            "response_format": {"type": "json_object"}
        }

        try:
            response = requests.post(self.endpoint, headers=headers, json=payload)
            response.raise_for_status()
            result_text = response.json()['choices'][0]['message']['content']
            
            # Clean up potential markdown formatting from OpenRouter
            if result_text.startswith("```json"):
                result_text = result_text[7:-3]
            elif result_text.startswith("```"):
                result_text = result_text[3:-3]
                
            return json.loads(result_text.strip())
        except Exception as e:
            print(f"Error calling LLM Judge: {e}")
            return {
                "strict_score": 0,
                "reasoning_score": 0,
                "hallucination_penalty": 0,
                "judge_reasoning": f"Judge error: {str(e)}"
            }
