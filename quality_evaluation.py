
import csv
import os
import sys
import time
from pipeline import answer_question, RETRIEVAL_SETTINGS

INPUT_FILE = "questions.csv"
OUTPUT_FILE = "quality_answers.csv"

if not os.path.exists(INPUT_FILE):
    print("ERROR: questions.csv not found.")
    sys.exit(1)

if os.path.exists(OUTPUT_FILE):
    print("ERROR: quality_answers.csv already exists.")
    print("Rename the old file before running again.")
    sys.exit(1)

if not os.environ.get("GROQ_API_KEY"):
    print("ERROR: GROQ_API_KEY is not configured.")
    sys.exit(1)

with open(INPUT_FILE, "r", encoding="utf-8-sig", newline="") as f:
    questions = list(csv.DictReader(f))

if not questions:
    print("ERROR: No questions found.")
    sys.exit(1)

settings = list(RETRIEVAL_SETTINGS.keys())

fields = [
    "question_number",
    "question",
    "expected_answer",
    "expected_paper_and_page",
    "retrieval_setting",
    "generated_answer",
    "citations",
    "retrieved_chunks",
    "status",
    "answer_grade"
]

total = len(questions) * len(settings)
completed = 0

print("RAG QUALITY EVALUATION")
print("Questions:", len(questions))
print("Retrieval settings:", settings)
print("Total planned requests:", total)
print("Starting evaluation...\n")

with open(OUTPUT_FILE, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    f.flush()

    for setting in settings:
        print("\nTesting:", setting)

        for number, item in enumerate(questions, start=1):
            completed += 1
            print(
                f"[{completed}/{total}] "
                f"Question {number}: ",
                end="",
                flush=True
            )

            try:
                result = answer_question(
                    item["question"],
                    setting=setting
                )

                answer = result["answer"]
                status = "ok"

                row = {
                    "question_number": number,
                    "question": item["question"],
                    "expected_answer": item["expected_answer"],
                    "expected_paper_and_page": item["expected_paper_and_page"],
                    "retrieval_setting": setting,
                    "generated_answer": answer,
                    "citations": "; ".join(result["citations"]),
                    "retrieved_chunks": result["retrieved_chunks"],
                    "status": status,
                    "answer_grade": ""
                }

                print("OK")

            except Exception as error:
                row = {
                    "question_number": number,
                    "question": item["question"],
                    "expected_answer": item["expected_answer"],
                    "expected_paper_and_page": item["expected_paper_and_page"],
                    "retrieval_setting": setting,
                    "generated_answer": "",
                    "citations": "",
                    "retrieved_chunks": 0,
                    "status": "error: " + str(error)[:200],
                    "answer_grade": ""
                }

                print("ERROR")

            writer.writerow(row)
            f.flush()
            time.sleep(1)

print("\nEVALUATION FINISHED")
print("Saved results to:", OUTPUT_FILE)
print("Total records:", completed)
print("Grades are intentionally blank for manual review.")
