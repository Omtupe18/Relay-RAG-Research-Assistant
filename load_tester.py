import asyncio
import httpx
import csv
import time
import json
import random
from datetime import datetime

SERVER = "http://127.0.0.1:8000"
CHAT_URL = SERVER + "/openai/v1/chat/completions"
ADMIN_URL = SERVER + "/admin/config"

CSV_FILE = "results.csv"

# Step 9 settings
MAX_RETRIES = 3
MAX_WAIT_SECONDS = 30
QUEUE_WORKERS = 5
RETRY_JITTER_SECONDS = 0.5

# Queue control
request_semaphore = asyncio.Semaphore(QUEUE_WORKERS)

COLUMNS = [
    "request_id",
    "scenario",
    "source",
    "start_time",
    "first_token_ms",
    "total_ms",
    "status",
    "retries",
    "tokens_in",
    "tokens_out",
    "retrieval_setting",
    "answer_grade"
]

request_id = 0


def initialize_csv():
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()


def save_result(row):
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writerow(row)


async def configure_server(client, settings):
    response = await client.post(ADMIN_URL, json=settings)
    print("Server configuration:", response.json())


async def send_request(client, scenario):

    global request_id

    request_id += 1
    current_id = request_id

    start_time = datetime.now().isoformat()
    start = time.perf_counter()
    deadline = start + MAX_WAIT_SECONDS

    first_token_ms = None
    tokens_out = 0
    retries = 0
    status = "error"

    payload = {
        "model": "fake-groq",
        "messages": [
            {
                "role": "user",
                "content": "Explain attention in machine learning."
            }
        ],
        "stream": True
    }

    while True:

        remaining = deadline - time.perf_counter()

        if remaining <= 0:
            status = "give_up_timeout"
            break

        # Wait for an available queue slot
        try:
            await asyncio.wait_for(
                request_semaphore.acquire(),
                timeout=remaining
            )

        except asyncio.TimeoutError:
            status = "give_up_timeout"
            break

        retry_delay = None

        try:

            async with client.stream(
                "POST",
                CHAT_URL,
                json=payload,
                timeout=min(120, max(0.1, deadline - time.perf_counter()))
            ) as response:

                if response.status_code == 429:

                    await response.aread()
                    error_body = response.json()

                    message = error_body.get(
                        "error", {}
                    ).get("message", "")

                    # Daily budget exhausted: do not retry
                    if "Daily budget exhausted" in message:

                        status = "daily_budget_exhausted"

                        print(
                            f"Request {current_id}: "
                            "Daily budget exhausted. "
                            "Please try again tomorrow."
                        )

                        break

                    # Rate limit: prepare retry
                    retry_after = response.headers.get(
                        "retry-after", "1"
                    )

                    try:
                        retry_after = float(retry_after)
                    except (ValueError, TypeError):
                        retry_after = 1.0

                    jitter = random.uniform(
                        0, RETRY_JITTER_SECONDS
                    )

                    retry_delay = retry_after + jitter

                    if retries >= MAX_RETRIES:
                        status = "give_up_max_retries"
                        break

                    if retry_delay >= deadline - time.perf_counter():
                        status = "give_up_timeout"
                        break

                elif response.status_code != 200:

                    status = f"error_{response.status_code}"
                    break

                else:

                    status = "ok"

                    async for line in response.aiter_lines():

                        if line.startswith("data: "):

                            data = line[6:]

                            if data == "[DONE]":
                                break

                            chunk = json.loads(data)

                            content = chunk["choices"][0]["delta"].get(
                                "content", ""
                            )

                            if content:

                                if first_token_ms is None:

                                    first_token_ms = (
                                        time.perf_counter() - start
                                    ) * 1000

                                tokens_out += len(content.split())

                    break

        except httpx.TimeoutException:

            status = "timeout"
            break

        except Exception as error:

            status = "error"

            print(
                f"Request {current_id} exception: {error}"
            )

            break

        finally:

            request_semaphore.release()

        # Wait outside the queue before retrying
        if retry_delay is not None:

            print(
                f"Request {current_id}: "
                f"Rate limited. Retrying after "
                f"{retry_delay:.2f} seconds."
            )

            await asyncio.sleep(retry_delay)

            retries += 1

    total_ms = (time.perf_counter() - start) * 1000

    row = {
        "request_id": current_id,
        "scenario": scenario,
        "source": "stand-in",
        "start_time": start_time,
        "first_token_ms": (
            round(first_token_ms, 2)
            if first_token_ms is not None else ""
        ),
        "total_ms": round(total_ms, 2),
        "status": status,
        "retries": retries,
        "tokens_in": 6,
        "tokens_out": tokens_out,
        "retrieval_setting": "none",
        "answer_grade": ""
    }

    save_result(row)

    print(
        f"Request {current_id} | "
        f"{scenario} | {status} | "
        f"Retries: {retries} | "
        f"{round(total_ms, 2)} ms"
    )


async def steady_test(client):

    print("\n--- STEADY TEST ---")

    await configure_server(client, {
        "reset": True,
        "request_limit": 10,
        "daily_limit": 100
    })

    for _ in range(15):

        await send_request(client, "steady")

        await asyncio.sleep(1)


async def burst_test(client):

    print("\n--- BURST TEST ---")

    await configure_server(client, {
        "reset": True,
        "request_limit": 10,
        "daily_limit": 500
    })

    await asyncio.gather(
        *[
            send_request(client, "burst")
            for _ in range(200)
        ]
    )


async def overload_test(client):

    print("\n--- SUSTAINED OVERLOAD TEST ---")

    await configure_server(client, {
        "reset": True,
        "request_limit": 10,
        "daily_limit": 500
    })

    for batch in range(3):

        await asyncio.gather(
            *[
                send_request(client, "sustained_overload")
                for _ in range(30)
            ]
        )

        await asyncio.sleep(2)


async def halved_limit_test(client):

    print("\n--- HALVED LIMIT TEST ---")

    await configure_server(client, {
        "reset": True,
        "request_limit": 5,
        "daily_limit": 100
    })

    await asyncio.gather(
        *[
            send_request(client, "limit_halved")
            for _ in range(10)
        ]
    )


async def daily_budget_test(client):

    print("\n--- DAILY BUDGET TEST ---")

    await configure_server(client, {
        "reset": True,
        "request_limit": 100,
        "daily_limit": 5
    })

    await asyncio.gather(
        *[
            send_request(client, "daily_budget_exhausted")
            for _ in range(10)
        ]
    )


async def main():

    initialize_csv()

    async with httpx.AsyncClient() as client:

        await steady_test(client)

        await burst_test(client)

        await overload_test(client)

        await halved_limit_test(client)

        await daily_budget_test(client)

    print("\nAll load tests completed!")
    print("Results saved in results.csv")


if __name__ == "__main__":
    asyncio.run(main())