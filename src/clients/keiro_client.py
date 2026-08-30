import os
import time
import requests
import json

class KeiroClient:
    def __init__(self):
        self.api_key = os.getenv("KEIRO_API_KEY")
        if not self.api_key:
            raise ValueError("KEIRO_API_KEY not found in environment")
        self.endpoint = "https://kierolabs.space/api/webagents/research"
        # "https://kierolabs.space/api/webagents/research"
        # Or locally: "http://localhost:8000/api/webagents/research" 

    def run_query(self, query: str) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "query": query,
            "research_depth": "high",
            "research_mode": "academic",
            "outputs": ["summary", "detailed_answer", "sources", "claims"]
        }

        start_time = time.time()
        try:
            response = requests.post(self.endpoint, headers=headers, json=payload, timeout=300)
            response.raise_for_status()
            data = response.json()
            total_latency_ms = (time.time() - start_time) * 1000

            # Parse expected metadata
            meta = data.get("metadata", {})
            token_usage = meta.get("token_usage", {})
            total_tokens = token_usage.get("total_tokens", 0)
            
            llm_input_tokens = token_usage.get("llm_input_tokens", 0)
            llm_output_tokens = token_usage.get("llm_output_tokens", 0)
            embedding_tokens = token_usage.get("embedding_tokens", 0)
            
            breakdown = token_usage.get("breakdown", {})
            planning_input = breakdown.get("query_planning", {}).get("input", 0)
            planning_output = breakdown.get("query_planning", {}).get("output", 0)
            synthesis_input = breakdown.get("synthesis", {}).get("input", 0)
            synthesis_output = breakdown.get("synthesis", {}).get("output", 0)
            
            credits_used = meta.get("credits_used", 0)

            # Ensure data shape matches the synchronous endpoint specs
            result_data = data.get("data", data) # Some endpoints wrap in 'data'
            
            return {
                "success": True,
                "latency_ms": total_latency_ms,
                "total_tokens": total_tokens,
                "llm_input_tokens": llm_input_tokens,
                "llm_output_tokens": llm_output_tokens,
                "embedding_tokens": embedding_tokens,
                "planning_input_tokens": planning_input,
                "planning_output_tokens": planning_output,
                "synthesis_input_tokens": synthesis_input,
                "synthesis_output_tokens": synthesis_output,
                "token_usage_raw": json.dumps(token_usage),
                "credits_used": credits_used,
                "summary": result_data.get("summary", ""),
                "detailed_answer": result_data.get("detailed_answer", ""),
                "sources": result_data.get("sources", []),
                "claims": result_data.get("claims", []),
                "search_iterations": result_data.get("research_status", {}).get("iterations", 0),
                "early_exit": result_data.get("research_status", {}).get("early_exit", False)
            }
        except Exception as e:
            total_latency_ms = (time.time() - start_time) * 1000
            print(f"KeiroClient Error for query '{query}': {e}")
            return {
                "success": False,
                "latency_ms": total_latency_ms,
                "error": str(e)
            }
