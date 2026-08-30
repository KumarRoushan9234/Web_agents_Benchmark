import os
import json
from dotenv import load_dotenv

def fetch_datasets():
    load_dotenv()  # Load the .env file to get HF_TOKEN
    
    print("Fetching datasets from HuggingFace...")
    try:
        from datasets import load_dataset
    except ImportError:
        print("Please 'pip install datasets' first.")
        return

    # Create directories
    os.makedirs("dataset/gaia", exist_ok=True)
    os.makedirs("dataset/frames", exist_ok=True)
    
    # 1. Fetch GAIA (2023_all split=validation -> this is the dev set with answers)
    print("Downloading GAIA Validation set...")
    hf_token = os.getenv("HF_TOKEN")
    if not hf_token:
        print("WARNING: GAIA is a gated dataset! You must set HF_TOKEN in your .env file to download it.")
        print("Get your token here: https://huggingface.co/settings/tokens")
        print("And make sure you have accepted the GAIA agreement on their HuggingFace page.")
    
    try:
        # Pass the token directly if available, otherwise rely on huggingface-cli login
        gaia_ds = load_dataset("gaia-benchmark/GAIA", "2023_all", split="validation", token=hf_token)
        
        gaia_list = []
        for row in gaia_ds:
            # Only keep questions that do not require file attachments (text-only)
            if not row.get("file_name"):
                gaia_list.append({
                    "task_id": row.get("task_id"),
                    "query": row.get("Question"),
                    "ground_truth_answer": row.get("Final answer"),
                    "level": row.get("Level")
                })
        
        gaia_path = "dataset/gaia/gaia_dev_text.json"
        with open(gaia_path, "w", encoding="utf-8") as f:
            json.dump(gaia_list, f, indent=2)
        print(f"Saved {len(gaia_list)} text-only GAIA questions to {gaia_path}")
    except Exception as e:
        print(f"Failed to fetch GAIA: {e}")

    # 2. Fetch FRAMES
    print("Downloading FRAMES dataset...")
    try:
        frames_ds = load_dataset("google/frames-benchmark", split="test")
        frames_list = []
        for i, row in enumerate(frames_ds):
            # Evaluate the stringified array to an actual python list
            import ast
            wiki_links = []
            try:
                if row.get("wiki_links"):
                    wiki_links = ast.literal_eval(row.get("wiki_links"))
            except:
                pass
                
            frames_list.append({
                "task_id": str(i),
                "query": row.get("Prompt"),
                "ground_truth_answer": row.get("Answer"),
                "supporting_urls": wiki_links
            })
            
        frames_path = "dataset/frames/frames_full.json"
        with open(frames_path, "w", encoding="utf-8") as f:
            json.dump(frames_list, f, indent=2)
        print(f"Saved {len(frames_list)} FRAMES questions to {frames_path}")
        
    except Exception as e:
        print(f"Failed to fetch FRAMES: {e}")

    # 3. Fetch SimpleQA
    print("Downloading SimpleQA dataset...")
    os.makedirs("dataset/simpleqa", exist_ok=True)
    try:
        simpleqa_ds = load_dataset("OpenEvals/SimpleQA", split="test")
        simpleqa_list = []
        for i, row in enumerate(simpleqa_ds):
            simpleqa_list.append({
                "task_id": f"simpleqa-{i}",
                "query": row.get("problem"),
                "ground_truth_answer": row.get("answer")
            })
            
        simpleqa_path = "dataset/simpleqa/simpleqa_full.json"
        with open(simpleqa_path, "w", encoding="utf-8") as f:
            json.dump(simpleqa_list, f, indent=2)
        print(f"Saved {len(simpleqa_list)} SimpleQA questions to {simpleqa_path}")
    except Exception as e:
        print(f"Failed to fetch SimpleQA: {e}")

    # 4. Fetch FreshQA
    print("Downloading FreshQA dataset...")
    os.makedirs("dataset/freshqa", exist_ok=True)
    try:
        freshqa_ds = load_dataset("natyou/freshqa_10_06", split="test")
        freshqa_list = []
        for i, row in enumerate(freshqa_ds):
            # FreshQA has multiple valid answers, answer_0 is primary
            # We collect all non-null answers to use for evaluation
            answers = [row.get(f"answer_{j}") for j in range(10) if row.get(f"answer_{j}")]
            
            freshqa_list.append({
                "task_id": str(row.get("id", f"freshqa-{i}")),
                "query": row.get("question"),
                "ground_truth_answer": answers[0] if answers else "",
                "valid_answers": answers,
                "fact_type": row.get("fact_type"),
                "false_premise": row.get("false_premise")
            })
            
        freshqa_path = "dataset/freshqa/freshqa_full.json"
        with open(freshqa_path, "w", encoding="utf-8") as f:
            json.dump(freshqa_list, f, indent=2)
        print(f"Saved {len(freshqa_list)} FreshQA questions to {freshqa_path}")
    except Exception as e:
        print(f"Failed to fetch FreshQA: {e}")

if __name__ == "__main__":
    fetch_datasets()
