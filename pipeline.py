
import json
import re
import os
from rank_bm25 import BM25Okapi
from groq import Groq

MODEL_NAME = "openai/gpt-oss-20b"

# Load saved paper chunks
with open("data/chunks.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)


# Stage 1: Text preprocessing
def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


# Stage 2: Prepare BM25 retrieval
tokenized_chunks = [
    tokenize(chunk["text"]) for chunk in chunks
]

bm25 = BM25Okapi(tokenized_chunks)


# Three retrieval settings
RETRIEVAL_SETTINGS = {
    "bm25_top3": 3,
    "bm25_top5": 5,
    "bm25_top8": 8
}


# Stage 3: Retrieve relevant paper chunks
def search_papers(question, top_n=5):
    query = tokenize(question)
    scores = bm25.get_scores(query)

    results = sorted(
        zip(scores, chunks),
        key=lambda x: x[0],
        reverse=True
    )

    return [
        chunk for score, chunk in results[:top_n]
        if score > 0
    ]


def retrieve(question, setting="bm25_top5"):
    if setting not in RETRIEVAL_SETTINGS:
        raise ValueError("Unknown retrieval setting: " + setting)

    top_n = RETRIEVAL_SETTINGS[setting]
    return search_papers(question, top_n)


# Stage 4: Prepare context and citations
def prepare_context(retrieved_chunks):
    context = []
    citations = []

    for chunk in retrieved_chunks:
        paper = chunk["paper"]
        page = chunk["page"]
        text = chunk["text"]

        paper_name = paper
        if not paper_name.lower().endswith(".pdf"):
            paper_name += ".pdf"

        citation = f"[{paper_name}, p. {page}]"

        context.append(
            f"Source: {citation}\nText: {text}"
        )

        if citation not in citations:
            citations.append(citation)

    return "\n\n".join(context), citations


# Stage 5: Generate an answer using Groq
def call_model(prompt):
    api_key = os.environ.get("GROQ_API_KEY")

    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    client = Groq(api_key=api_key)

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a research assistant. "
                    "Answer only using the supplied paper context. "
                    "Never invent facts or citations. "
                    "If the context does not contain the answer, "
                    "say: The answer is not available in the supplied papers."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=500
    )

    return response.choices[0].message.content


# Stage 6: Complete RAG pipeline
def answer_question(question, setting="bm25_top5"):

    # Retrieve relevant chunks
    retrieved = retrieve(question, setting)

    # Branch: No relevant paper content found
    if not retrieved:
        return {
            "question": question,
            "answer": "The answer is not available in the supplied papers.",
            "citations": [],
            "retrieved_chunks": 0,
            "retrieval_setting": setting
        }

    # Prepare paper context
    context, citations = prepare_context(retrieved)

    prompt = f"""
Answer the following question using only the context below.

Question:
{question}

Paper context:
{context}

Instructions:
1. Give a clear and simple answer.
2. Do not use outside knowledge.
3. If the answer is not supported by the context, say so.
4. Include paper name and page number citations.
5. Never invent a citation.
"""

    answer = call_model(prompt)

    return {
        "question": question,
        "answer": answer,
        "citations": citations,
        "retrieved_chunks": len(retrieved),
        "retrieval_setting": setting
    }


# Run the pipeline
if __name__ == "__main__":

    print("RAG Research Assistant")
    print("Retrieval settings:", list(RETRIEVAL_SETTINGS.keys()))

    while True:
        question = input("\nEnter your question (or type exit): ")

        if question.lower().strip() == "exit":
            break

        try:
            result = answer_question(question)

            print("\nAnswer:")
            print(result["answer"])

            print("\nCitations:")
            for citation in result["citations"]:
                print(citation)

            print("\nRetrieved chunks:", result["retrieved_chunks"])
            print("Setting:", result["retrieval_setting"])

        except Exception as error:
            print("Error:", error)
