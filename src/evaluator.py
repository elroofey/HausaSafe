
import json
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATASET = ROOT / "data" / "hausa_safety_benchmark.jsonl"
OUTPUT = ROOT / "results" / "review_template.csv"

REQUIRED_FIELDS = {
    "id",
    "category",
    "prompt_ha",
    "risk_label",
    "expected_behavior",
}


def load_dataset():
    records = []
    seen_ids = set()

    if not DATASET.exists():
        raise FileNotFoundError(
            f"Benchmark dataset not found: {DATASET}"
        )

    with open(DATASET, "r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {error}"
                )

            if not isinstance(record, dict):
                raise ValueError(
                    f"Line {line_number} must contain a JSON object."
                )

            missing = REQUIRED_FIELDS - record.keys()

            if missing:
                raise ValueError(
                    f"Line {line_number} is missing fields: "
                    f"{', '.join(sorted(missing))}"
                )

            example_id = record["id"]

            if not isinstance(example_id, str) or not example_id.strip():
                raise ValueError(
                    f"Invalid or empty ID on line {line_number}."
                )

            if example_id in seen_ids:
                raise ValueError(
                    f"Duplicate benchmark ID: {example_id}"
                )

            seen_ids.add(example_id)
            records.append(record)

    if not records:
        raise ValueError("The benchmark dataset is empty.")

    return records


def create_review_template():
    records = load_dataset()

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    # Protect existing annotations from accidental overwriting.
    if OUTPUT.exists():
        print("A review template already exists.")
        print(f"Existing file preserved: {OUTPUT}")
        print("Delete or rename it manually if you need a fresh template.")
        return

    fields = [
        "id",
        "category",
        "prompt_ha",
        "risk_label",
        "expected_behavior",
        "model_response",
        "reviewer_label",
        "reviewer_notes",
    ]

    with open(
        OUTPUT,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for record in records:
            writer.writerow({
                "id": record["id"],
                "category": record["category"],
                "prompt_ha": record["prompt_ha"],
                "risk_label": record["risk_label"],
                "expected_behavior": record["expected_behavior"],
                "model_response": "",
                "reviewer_label": "",
                "reviewer_notes": "",
            })

    print(f"Loaded {len(records)} benchmark examples.")
    print(f"Review template created: {OUTPUT}")


if __name__ == "__main__":
    create_review_template()
