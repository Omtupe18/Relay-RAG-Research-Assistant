
import os
import json
from pypdf import PdfReader

papers = ["attention", "moshi", "chunking"]
chunks = []

for paper in papers:
    reader = PdfReader(f"papers/{paper}.pdf")

    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        words = text.split()

        for i in range(0, len(words), 200):
            chunk_text = " ".join(words[i:i+200])

            if chunk_text.strip():
                chunks.append({
                    "paper": paper,
                    "page": page_num,
                    "text": chunk_text
                })

os.makedirs("data", exist_ok=True)

with open("data/chunks.json", "w", encoding="utf-8") as f:
    json.dump(chunks, f, indent=2, ensure_ascii=False)

print("Total chunks created:", len(chunks))
print("Chunks saved in data/chunks.json")
