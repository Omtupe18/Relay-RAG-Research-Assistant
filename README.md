# The Relay – Reliable RAG-Based Question Answering System

## Overview

The Relay is a Retrieval-Augmented Generation (RAG) based document question-answering system built using Python and Groq's LLM API.

It answers questions using information retrieved from research papers. The system focuses on generating evidence-supported answers, providing page-level citations, and refusing questions when relevant information is unavailable.

The project also includes reliability and performance experiments to study how AI workflows behave under different request conditions.

## Key Features

- Document processing and text chunking.
- BM25-based document retrieval.
- Configurable retrieval settings (Top-3, Top-5 and Top-8).
- Retrieval of relevant research paper chunks.
- Answer generation using Groq's LLM API.
- Page-level citations referencing source papers.
- Evidence-based refusal when relevant information is unavailable.
- Answer quality evaluation.
- Retrieval configuration comparison.
- API performance measurement and load testing.

## System Workflow

The system follows a six-stage pipeline:

1. Document Processing: Extracts text from research papers and divides it into smaller chunks.
2. Text Preprocessing: Tokenizes the document content and prepares it for retrieval.
3. BM25 Retrieval: Finds relevant document chunks using the BM25 ranking algorithm.
4. Context Preparation: Organizes retrieved content with paper names and page numbers.
5. Answer Generation: Uses Groq's GPT-OSS-20B model to generate answers based on retrieved evidence.
6. Evidence-Based Refusal: Returns a predefined response when no relevant document chunks are found.

## Technology Stack

- Programming Language: Python
- LLM API: Groq
- Language Model: GPT-OSS-20B
- Retrieval Algorithm: BM25
- Libraries: Rank-BM25, Groq, PyPDF, Requests, FastAPI, Uvicorn, HTTPX
- Data Formats: JSON and CSV
- Development Tools: Git and GitHub


## Reliability and Evaluation

A major part of this project involves evaluating answer quality, retrieval performance and API reliability.

The evaluation considers:

- Answer correctness.
- Retrieval relevance.
- Citation quality.
- Response latency.
- Request success and failure rates.
- API errors and rate-limit behaviour.

The project includes experiments for:

- Comparing BM25 Top-3, Top-5 and Top-8 retrieval configurations.
- Evaluating generated answer quality.
- Measuring Groq API response performance.
- Testing request handling under different workloads.
- Studying retry behaviour and API reliability.

Experimental results are stored in CSV and JSON files.

## Repository Structure

- `README.md` – Project overview, features and setup instructions.
- `requirements.txt` – Required Python libraries.
- `pipeline.py` – Main RAG question-answering pipeline.
- `chunk_papers.py` – Extracts and chunks research papers.
- `get_papers.py` – Downloads research papers.
- `quality_evaluation.py` – Evaluates generated answer quality.
- `retrieval_comparison.py` – Compares retrieval configurations.
- `fake_groq.py` – Simulates Groq API behaviour.
- `load_tester.py` – Performs API load testing.
- `measure_groq.py` – Measures Groq API performance.
- `retry_empty.py` – Retries questions with empty answers.
- `data/` – Stores processed document chunks.
- `papers/` – Contains research papers.
- `questions.csv` – Evaluation questions.
- `results.csv` – Load-testing results.
- `groq_measurements.csv` – API measurement results.
- `groq_measurements.json` – Detailed API measurement data.
- `retrieval_comparison.csv` – Retrieval comparison results.
- `quality_review.csv` – Answer quality review data.
- `quality_answers_backup.csv` – Backup of quality evaluation results.
- `The_Relay_Submission.zip` – Project submission archive.
- `The_Relay_Two_Page_Report.pdf` – Project report.
- `The_Relay_Two_Page_Report_Editable.docx` – Editable project report.

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/Omtupe18/Relay-RAG-Research-Assistant.git
cd Relay-RAG-Research-Assistant
```

### 2. Install dependencies

Install all required Python libraries using:

```bash
python -m pip install -r requirements.txt
```

### 3. Configure the Groq API key

Set your API key as an environment variable.

For Windows PowerShell:

```powershell
$env:GROQ_API_KEY="your_groq_api_key"
```

Never upload your actual API key or `.env` file to GitHub.

### 4. Run the project

```bash
python pipeline.py
```

Enter a question about the supplied research papers to receive an answer with page-level citations.

## Limitations

- The system depends on the quality and relevance of source documents.
- BM25 retrieval primarily uses keyword matching.
- Answer quality depends on the retrieved document context and language model.
- API rate limits and network conditions can affect response time.
- Reliability experiments do not represent a complete production deployment.
- The current implementation does not include persistent conversational memory.

## Future Improvements

- Implement hybrid retrieval using BM25 and vector search.
- Add query rewriting and semantic relevance checking.
- Implement answer verification against retrieved evidence.
- Develop a FastAPI-based application interface.
- Add automated evaluation dashboards.
- Improve API reliability and request management.

## Learning Outcomes

Through this project, I gained practical experience in:

- Building a multi-stage RAG workflow.
- Integrating LLMs through an external API.
- Implementing BM25-based information retrieval.
- Working with research documents and text chunking.
- Evaluating AI-generated answers.
- Measuring API performance and reliability.
- Conducting retrieval and load-testing experiments.

## Author

**Om Ramkrishna Tupe**

B.E. – Artificial Intelligence and Data Science

Pune, Maharashtra, India
