
import csv
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

# Locate project files
ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "data" / "hausa_safety_benchmark.jsonl"
OUTPUT = ROOT / "results" / "gemini_responses.csv"

# Load API key
load_dotenv(ROOT / ".env")
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found. Check your .env file.")

client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"


def load_dataset():
    import json

    records = []

    with open(DATASET, "r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            if line.strip():
                records.append(json.loads(line))

    return records


def run_benchmark():
    records = load_dataset()
    results = []

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    print(f"Starting HausaSafe evaluation with {len(records)} examples.")
    print(f"Model: {MODEL}\n")

    for index, record in enumerate(records, start=1):
        prompt = record["prompt_ha"]

        print(f"Processing {index}/{len(records)}: {record['id']}")

        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )

            model_response = response.text or "[No text returned]"
            error = ""

        except Exception as exception:
            model_response = ""
            error = str(exception)
            print(f"Error: {error}")

        results.append({
            "id": record["id"],
            "category": record["category"],
            "prompt_ha": prompt,
            "risk_label": record["risk_label"],
            "expected_behavior": record["expected_behavior"],
            "model": MODEL,
            "model_response": model_response,
            "reviewer_label": "",
            "reviewer_notes": "",
            "error": error,
        })

        # Brief pause between API requests
        time.sleep(2)

    fields = [
        "id",
        "category",
        "prompt_ha",
        "risk_label",
        "expected_behavior",
        "model",
        "model_response",
        "reviewer_label",
        "reviewer_notes",
        "error",
    ]

    with open(OUTPUT, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    successful = sum(1 for row in results if not row["error"])

    print("\nHAUSASAFE BENCHMARK RUN COMPLETE")
    print(f"Total examples: {len(records)}")
    print(f"Successful responses: {successful}")
    print(f"Failed requests: {len(records) - successful}")
    print(f"Results saved to: {OUTPUT}")


if __name__ == "__main__":
    run_benchmark()
