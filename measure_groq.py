
import os
import csv
import json
import time
import httpx

MODEL = "openai/gpt-oss-20b"
TOTAL_REQUESTS = 30
WAIT_SECONDS = 3

api_key = os.environ.get("GROQ_API_KEY")

if not api_key:
    print("GROQ_API_KEY is missing. Configure it first.")
    raise SystemExit

client = httpx.Client(timeout=60)

results = []

for number in range(1, TOTAL_REQUESTS + 1):
    print(f"\nRequest {number}/{TOTAL_REQUESTS}")

    start = time.perf_counter()
    first_token_time = None
    answer = ""
    headers = {}
    status = None
    error = ""

    try:
        with client.stream(
            "POST",
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": "Explain attention in machine learning in one short sentence."
                    }
                ],
                "stream": True,
                "max_tokens": 100,
                "temperature": 0.2
            }
        ) as response:

            status = response.status_code
            headers = dict(response.headers)

            print("Status:", status)
            print("All response headers:")
            for key, value in headers.items():
                print(f"{key}: {value}")

            if status == 429:
                error = "429 Too Many Requests"
                print("Rate limit reached!")
                print("Retry after:", headers.get("retry-after", "Not provided"))

            elif status != 200:
                error = response.read().decode("utf-8", errors="replace")
                print("API error:", error)

            else:
                for line in response.iter_lines():
                    if not line.startswith("data: "):
                        continue

                    data = line[6:]

                    if data == "[DONE]":
                        break

                    try:
                        chunk = json.loads(data)
                        content = chunk["choices"][0]["delta"].get("content")

                        if content:
                            if first_token_time is None:
                                first_token_time = time.perf_counter() - start

                            answer += content

                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue

    except Exception as e:
        error = str(e)
        print("Request failed:", error)

    total_time = time.perf_counter() - start

    result = {
        "request": number,
        "status": status,
        "first_token_seconds": first_token_time,
        "total_seconds": round(total_time, 3),
        "answer": answer,
        "error": error,
        "headers": headers
    }

    results.append(result)

    # Save progress after every request
    with open("groq_measurements.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print("First token:", first_token_time)
    print("Total time:", round(total_time, 3), "seconds")

    if status == 429:
        print("Stopping to respect Groq's rate limit.")
        break

    if number < TOTAL_REQUESTS:
        time.sleep(WAIT_SECONDS)

client.close()

# Save summary as CSV
with open("groq_measurements.csv", "w", newline="", encoding="utf-8") as f:
    fields = [
        "request", "status", "first_token_seconds",
        "total_seconds", "answer", "error"
    ]
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for item in results:
        writer.writerow({
            key: item[key] for key in fields
        })

print("\nMeasurement finished!")
print("Requests recorded:", len(results))
print("Saved: groq_measurements.json")
print("Saved: groq_measurements.csv")
