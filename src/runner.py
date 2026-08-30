import os
import sys
import json
import csv
import time
import argparse
import threading
import math
import concurrent.futures
from dotenv import load_dotenv

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
load_dotenv()

from src.clients.keiro_client import KeiroClient
from src.evaluator.judge import LLMJudge
from src.exporters.gaia_exporter import GaiaExporter
from src.exporters.frames_exporter import FramesExporter
from src.exporters.simpleqa_exporter import SimpleQAExporter
from src.exporters.freshqa_exporter import FreshQAExporter

# Thread lock to prevent CSV/JSONL file corruption when writing concurrently
file_write_lock = threading.Lock()

def append_to_csv(csv_file, data_dict):
    with file_write_lock:
        file_exists = os.path.isfile(csv_file)
        with open(csv_file, 'a', newline='', encoding='utf-8') as output_file:
            dict_writer = csv.DictWriter(output_file, fieldnames=data_dict.keys())
            if not file_exists:
                dict_writer.writeheader()
            dict_writer.writerow(data_dict)

def process_question(current_idx, item, keiro, judge, csv_report_path, exporter, dataset_name):
    query = item.get("query")
    ground_truth = item.get("ground_truth_answer")
    task_id = item.get("task_id", str(current_idx))

    print(f"[Idx: {current_idx}] Agent researching: '{query[:50]}...'")
    
    # Simple retry logic for 502/504 Gateway errors
    max_retries = 2
    agent_result = {}
    for attempt in range(max_retries):
        agent_result = keiro.run_query(query)
        if agent_result.get("success"):
            break
        
        err_msg = str(agent_result.get("error", ""))
        if "502" in err_msg or "504" in err_msg or "500" in err_msg:
            print(f"[Idx: {current_idx}] API Error ({err_msg}). Retrying {attempt+1}/{max_retries}...")
            time.sleep(5)
        else:
            break

    if not agent_result.get("success"):
        print(f"[Idx: {current_idx}] API Error Failed: {agent_result.get('error')}. Skipping grading.")
        return
        
    print(f"[Idx: {current_idx}] Grading output with LLM Judge...")
    
    # Safely extract formatting
    summary = agent_result.get("summary", "")
    if isinstance(summary, dict) or isinstance(summary, list):
        summary = json.dumps(summary)
        
    detailed = agent_result.get("detailed_answer", "")
    if isinstance(detailed, dict) or isinstance(detailed, list):
        detailed = json.dumps(detailed)
        
    agent_output = str(summary) + "\n" + str(detailed)
    citations = agent_result.get("sources", [])
    
    judge_score = judge.evaluate(
        query=query,
        ground_truth=ground_truth,
        agent_output=agent_output,
        agent_citations=citations
    )
    
    print(f"[Idx: {current_idx}] Score: Strict={judge_score.get('strict_score')} | Partial={judge_score.get('reasoning_score')}")

    # Calculate credits manually to verify against the API: 7 base + tokens/1000
    total_toks = agent_result.get("total_tokens", 0)
    calculated_credits = 7 + math.ceil(total_toks / 1000)

    # Save to CSV (row-by-row checkpointing safely)
    append_to_csv(csv_report_path, {
        "dataset_index": current_idx,
        "task_id": task_id,
        "query": query,
        "model_answer": agent_output,
        "ground_truth_answer": ground_truth,
        "strict_score": judge_score.get("strict_score"),
        "reasoning_score": judge_score.get("reasoning_score"),
        "hallucination_penalty": judge_score.get("hallucination_penalty"),
        "judge_reasoning": judge_score.get("judge_reasoning"),
        "latency_ms": agent_result.get("latency_ms"),
        "total_tokens": total_toks,
        "llm_input_tokens": agent_result.get("llm_input_tokens"),
        "llm_output_tokens": agent_result.get("llm_output_tokens"),
        "embedding_tokens": agent_result.get("embedding_tokens"),
        "planning_input_tokens": agent_result.get("planning_input_tokens"),
        "planning_output_tokens": agent_result.get("planning_output_tokens"),
        "synthesis_input_tokens": agent_result.get("synthesis_input_tokens"),
        "synthesis_output_tokens": agent_result.get("synthesis_output_tokens"),
        "token_usage_raw": agent_result.get("token_usage_raw"),
        "credits_used_api": agent_result.get("credits_used"),
        "calculated_credits": calculated_credits,
        "search_iterations": agent_result.get("search_iterations")
    })

    # Official Leaderboard Export (safely)
    with file_write_lock:
        if dataset_name == "gaia":
            exporter.append_result(task_id, agent_output)
        elif dataset_name == "frames":
            exporter.append_result(task_id, agent_output, citations)
        elif dataset_name == "simpleqa":
            exporter.append_result(task_id, agent_output)
        elif dataset_name == "freshqa":
            exporter.append_result(task_id, agent_output, citations)

    print(f"[Idx: {current_idx}] Saved row to CSV & JSONL.")


def main():
    parser = argparse.ArgumentParser(description="WebAgent Industry-Grade Benchmark Runner")
    parser.add_argument("--dataset", choices=["gaia", "frames", "simpleqa", "freshqa"], required=True, help="Which dataset to run")
    parser.add_argument("--total-questions", type=int, default=10, help="Total number of questions to test in this run")
    parser.add_argument("--batch-size", type=int, default=1, help="Number of concurrent requests sent AT ONCE to the API")
    parser.add_argument("--start-idx", type=int, default=0, help="Starting index in the dataset")
    parser.add_argument("--output-dir", type=str, default="results", help="Directory to save the CSV and JSONL reports")
    args = parser.parse_args()

    print(f"Starting Benchmark Runner for {args.dataset.upper()}...")
    print(f"Total Questions to Test: {args.total_questions} | Concurrency (Batch Size): {args.batch_size} | Start Idx: {args.start_idx}")
    
    keiro = KeiroClient()
    judge = LLMJudge()
    os.makedirs(args.output_dir, exist_ok=True)
    
    csv_report_path = f"{args.output_dir}/{args.dataset}_Benchmark_Report.csv"

    # Load appropriate dataset and exporter
    if args.dataset == "gaia":
        dataset_path = "dataset/gaia/gaia_dev_text.json"
        exporter = GaiaExporter()
    elif args.dataset == "frames":
        dataset_path = "dataset/frames/frames_full.json"
        exporter = FramesExporter()
    elif args.dataset == "simpleqa":
        dataset_path = "dataset/simpleqa/simpleqa_full.json"
        exporter = SimpleQAExporter()
    elif args.dataset == "freshqa":
        dataset_path = "dataset/freshqa/freshqa_full.json"
        exporter = FreshQAExporter()

    if not os.path.exists(dataset_path):
        print(f"Error: {dataset_path} not found. Please run src/fetch_datasets.py first.")
        return

    with open(dataset_path, "r", encoding="utf-8") as f:
        full_dataset = json.load(f)
        
    end_idx = min(args.start_idx + args.total_questions, len(full_dataset))
    batch_subset = full_dataset[args.start_idx:end_idx]
    
    print(f"Loaded {len(batch_subset)} questions (Index {args.start_idx} to {end_idx - 1}).")

    # Run concurrently using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.batch_size) as executor:
        futures = []
        for i, item in enumerate(batch_subset):
            current_idx = args.start_idx + i
            # Submit the task to the thread pool
            futures.append(
                executor.submit(
                    process_question, 
                    current_idx, item, keiro, judge, csv_report_path, exporter, args.dataset
                )
            )
            
            # Optional: slight stagger so we don't blast the API at the exact same millisecond
            time.sleep(1)

        # Wait for all tasks to complete
        concurrent.futures.wait(futures)

    print(f"\nBatch complete! Results safely appended to {csv_report_path}")

if __name__ == "__main__":
    main()
