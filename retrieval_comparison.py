
import csv
import re
import pipeline

SETTINGS = {
    "bm25_top3": 3,
    "bm25_top5": 5,
    "bm25_top8": 8
}

with open("questions.csv", "r", encoding="utf-8-sig") as file:
    questions = list(csv.DictReader(file))

results = []

for question_data in questions:
    question = question_data["question"]
    expected = question_data["expected_paper_and_page"]

    if "Not covered" in expected:
        continue

    expected_sources = []

    for item in expected.split(";"):
        match = re.match(r"\s*(.+?)\s*-\s*Page\s*(.+)", item)

        if match:
            paper = match.group(1).strip().replace(".pdf", "")
            pages = re.findall(r"\d+", match.group(2))

            for page in pages:
                expected_sources.append((paper, int(page)))

    for setting, top_n in SETTINGS.items():
        retrieved = pipeline.search_papers(question, top_n=top_n)

        retrieved_sources = [
            (chunk["paper"].replace(".pdf", ""), int(chunk["page"]))
            for chunk in retrieved
        ]

        hit = any(
            source in retrieved_sources
            for source in expected_sources
        )

        results.append({
            "question": question,
            "setting": setting,
            "expected_sources": str(expected_sources),
            "retrieved_sources": str(retrieved_sources),
            "hit": hit
        })

with open("retrieval_comparison.csv", "w", newline="", encoding="utf-8") as file:
    writer = csv.DictWriter(file, fieldnames=results[0].keys())
    writer.writeheader()
    writer.writerows(results)

print("\nRETRIEVAL COMPARISON")
print("-" * 35)

for setting in SETTINGS:
    selected = [r for r in results if r["setting"] == setting]
    hits = sum(r["hit"] for r in selected)
    total = len(selected)
    rate = hits / total * 100

    print(f"{setting}: {hits}/{total} hits ({rate:.2f}%)")

print("\nSaved: retrieval_comparison.csv")
