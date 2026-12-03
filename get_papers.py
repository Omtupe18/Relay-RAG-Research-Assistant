
import requests

papers = {
    "attention": "1706.03762v7",
    "moshi": "2410.00037v1",
    "chunking": "2507.07955v2"
}

for name, version in papers.items():
    r = requests.get(
        f"https://arxiv.org/pdf/{version}",
        timeout=60
    )
    r.raise_for_status()

    with open(f"papers/{name}.pdf", "wb") as f:
        f.write(r.content)

    print(name, "saved", len(r.content), "bytes")
