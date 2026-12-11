
import csv
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "results" / "gemini_responses.csv"

load_dotenv(ROOT / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found. Check your .env file.")

client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash-lite"
MAX_ATTEMPTS = 3

RETRYABLE_ERRORS = (
    "503",
    "429",
    "UNAVAILABLE",
    "RESOURCE_EXHAUSTED",
    "500",
    "502",
    "504",
    "timeout",
)


def retry_request(prompt):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=prompt
            )

            return response.text or "[No text returned]", ""

        except Exception as error:
            error_message = str(error)

            print(f"Attempt {attempt} failed: {error_message}")

            is_retryable = any(
                term.lower() in error_message.lower()
                for term in RETRYABLE_ERRORS
            )

            if not is_retryable or attempt == MAX_ATTEMPTS:
                return "", error_message

            wait_time = 5 * attempt
            print(f"Retrying in {wait_time} seconds...")
            time.sleep(wait_time)


def main():
    if not INPUT.exists():
        raise FileNotFoundError(
            "gemini_responses.csv not found. Run the benchmark first."
        )

    with open(INPUT, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames
        rows = list(reader)

    failed_rows = [
        row for row in rows
        if row["error"].strip() or not row["model_response"].strip()
    ]

    print(f"Found {len(failed_rows)} failed or incomplete requests.")

    for row in failed_rows:
        print(f"\nRetrying {row['id']}...")

        response, error = retry_request(row["prompt_ha"])

        if response:
            row["model_response"] = response
            row["error"] = ""
            print(f"{row['id']} successfully recovered.")
        else:
            row["error"] = error
            print(f"{row['id']} still failed.")

        time.sleep(2)

    with open(INPUT, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    successful = sum(
        1 for row in rows
        if row["model_response"].strip() and not row["error"].strip()
    )

    print("\nRETRY PROCESS COMPLETE")
    print(f"Total examples: {len(rows)}")
    print(f"Successful responses: {successful}")
    print(f"Remaining failures: {len(rows) - successful}")
    print(f"Updated file: {INPUT}")


if __name__ == "__main__":
    main()
