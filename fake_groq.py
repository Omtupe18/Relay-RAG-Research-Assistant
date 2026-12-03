from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
import asyncio
import json
import time
import math
from datetime import date
from collections import deque

app = FastAPI(title="Fake Groq Server")


# Simulation settings
BASE_DELAY = 0.834
REQUEST_LIMIT = 10
DAILY_LIMIT = 100
RATE_LIMIT_WINDOW = 10
FAIL_EVERY = 7
LOAD_DELAY = 0.1
WORD_CHUNK_SIZE = 3
STREAM_INTERVAL = 0.05


# Server tracking
request_times = deque()
request_counter = 0
active_requests = 0
daily_request_count = 0
daily_date = date.today()

lock = asyncio.Lock()


@app.get("/health")
async def health():
    return {"status": "Fake Groq is running"}
@app.post("/admin/config")
async def admin_config(request: Request):

    global REQUEST_LIMIT
    global DAILY_LIMIT
    global daily_request_count
    global daily_date
    global request_counter

    settings = await request.json()

    async with lock:

        if "request_limit" in settings:
            REQUEST_LIMIT = int(settings["request_limit"])

        if "daily_limit" in settings:
            DAILY_LIMIT = int(settings["daily_limit"])

        if settings.get("reset", False):
            request_times.clear()
            daily_request_count = 0
            request_counter = 0
            daily_date = date.today()

    return {
        "request_limit": REQUEST_LIMIT,
        "daily_limit": DAILY_LIMIT,
        "daily_requests_used": daily_request_count,
        "status": "Configuration updated"
    }


@app.post("/openai/v1/chat/completions")
async def chat_completions(request: Request):

    global request_counter
    global active_requests
    global daily_request_count
    global daily_date

    body = await request.json()

    # Check rate limit and daily budget
    async with lock:

        # Reset daily count when a new day starts
        today = date.today()

        if today != daily_date:
            daily_request_count = 0
            daily_date = today

        # Check daily budget
        if daily_request_count >= DAILY_LIMIT:
            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "message": "Daily budget exhausted"
                    }
                }
            )

        now = time.monotonic()

        # Remove requests older than 60 seconds
        while request_times and now - request_times[0] >= RATE_LIMIT_WINDOW:
            request_times.popleft()

        # Check per-minute rate limit
        if len(request_times) >= REQUEST_LIMIT:

            retry_after = max(
                1,
                math.ceil(RATE_LIMIT_WINDOW - (now - request_times[0]))
            )

            return JSONResponse(
                status_code=429,
                content={
                    "error": {
                        "message": "Rate limit exceeded"
                    }
                },
                headers={
                    "retry-after": str(retry_after)
                }
            )

        # Count accepted requests
        request_times.append(now)
        daily_request_count += 1
        request_counter += 1

        current_request = request_counter

        # Simulate occasional server failure
        if current_request % FAIL_EVERY == 0:
            return JSONResponse(
                status_code=503,
                content={
                    "error": {
                        "message": "Simulated server failure"
                    }
                }
            )

        active_requests += 1
        current_load = active_requests

    # Delay increases under load
    delay = BASE_DELAY + (current_load - 1) * LOAD_DELAY

    answer = (
        "Attention helps a machine learning model focus on the "
        "most relevant information in its input."
    )

    # Normal non-streaming response
    if not body.get("stream", False):

        try:
            await asyncio.sleep(delay)

            return {
                "id": "fake-groq-response",
                "object": "chat.completion",
                "model": "fake-groq",
                "choices": [{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": answer
                    },
                    "finish_reason": "stop"
                }]
            }

        finally:
            async with lock:
                active_requests -= 1

    # Streaming response
    async def generate():

        global active_requests

        try:
            # Simulated time before first token
            await asyncio.sleep(delay)

            words = answer.split()

            for i in range(0, len(words), WORD_CHUNK_SIZE):

                part = " ".join(
                    words[i:i + WORD_CHUNK_SIZE]
                )

                chunk = {
                    "id": "fake-groq-response",
                    "object": "chat.completion.chunk",
                    "model": "fake-groq",
                    "choices": [{
                        "index": 0,
                        "delta": {
                            "content": part + " "
                        },
                        "finish_reason": None
                    }]
                }

                yield f"data: {json.dumps(chunk)}\n\n"

                await asyncio.sleep(STREAM_INTERVAL)

            yield "data: [DONE]\n\n"

        finally:
            async with lock:
                active_requests -= 1

    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )