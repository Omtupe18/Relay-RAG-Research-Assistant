
import csv
import os
import shutil
from pipeline import answer_question

INPUT_FILE = "quality_answers.csv"
BACKUP_FILE = "quality_answers_backup.csv"

if not os.path.exists(INPUT_FILE):
    raise FileNotFoundError(INPUT_FILE)

if os.path.exists(BACKUP_FILE):
    print("Backup already exists. Stopping to protect existing data.")
    raise SystemExit

shutil.copy2(INPUT_FILE, BACKUP_FILE)
print("Backup created:", BACKUP_FILE)

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
    fields = list(rows[0].keys())

empty_rows = [
    row for row in rows
    if not row["generated_answer"].strip()
]

print("Empty answers found:", len(empty_rows))

for i, row in enumerate(empty_rows, start=1):
    print(
        f"\nRetry {i}/{len(empty_rows)} | "
        f"Question {row['question_number']} | "
        f"{row['retrieval_setting']}"
    )

    try:
        result = answer_question(
            row["question"],
            setting=row["retrieval_setting"]
        )

        answer = (result["answer"] or "").strip()

        if answer:
            row["generated_answer"] = answer
            row["citations"] = "; ".join(result["citations"])
            row["retrieved_chunks"] = result["retrieved_chunks"]
            row["status"] = "ok"
            print("Recovered successfully.")
        else:
            row["status"] = "empty_response"
            print("Still empty.")

    except Exception as error:
        row["status"] = "retry_error: " + str(error)[:150]
        print("Retry failed:", str(error)[:150])

with open(INPUT_FILE, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

remaining = sum(
    1 for row in rows
    if not row["generated_answer"].strip()
)

print("\nRecovery finished.")
print("Remaining empty answers:", remaining)
print("Original backup:", BACKUP_FILE)
