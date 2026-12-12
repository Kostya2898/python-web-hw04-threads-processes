import time
from concurrent.futures import ThreadPoolExecutor

import requests

BASE_URL = "https://jsonplaceholder.typicode.com"
REQUEST_TIMEOUT = 5


def build_sources(user_id: int) -> dict[str, str]:
    return {
        "profile": f"{BASE_URL}/users/{user_id}",
        "posts": f"{BASE_URL}/users/{user_id}/posts",
        "albums": f"{BASE_URL}/users/{user_id}/albums",
        "photos": f"{BASE_URL}/photos?userId={user_id}&_limit=10",
    }


def fetch(name: str, url: str) -> dict:
    started = time.perf_counter()
    data, error = None, None
    try:
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        error = f"{type(exc).__name__}: {exc}"
    except ValueError:
        error = "Відповідь не є коректним JSON"
    return {
        "name": name,
        "data": data,
        "error": error,
        "time_ms": round((time.perf_counter() - started) * 1000, 1),
    }


def count(items) -> int | None:
    return len(items) if isinstance(items, list) else None


def collect_dashboard(user_id: int) -> dict:
    sources = build_sources(user_id)
    started = time.perf_counter()

    with ThreadPoolExecutor(max_workers=len(sources)) as executor:
        futures = {name: executor.submit(fetch, name, url) for name, url in sources.items()}
        results = {name: future.result() for name, future in futures.items()}

    total_ms = round((time.perf_counter() - started) * 1000, 1)
    sequential_ms = round(sum(r["time_ms"] for r in results.values()), 1)

    return {
        "user_id": user_id,
        "profile": results["profile"]["data"],
        "posts": results["posts"]["data"],
        "albums": results["albums"]["data"],
        "photos": results["photos"]["data"],
        "stats": {
            "posts_count": count(results["posts"]["data"]),
            "albums_count": count(results["albums"]["data"]),
            "photos_count": count(results["photos"]["data"]),
        },
        "errors": {name: r["error"] for name, r in results.items() if r["error"]},
        "timing": {
            "total_ms": total_ms,
            "requests_ms": {name: r["time_ms"] for name, r in results.items()},
            "sequential_estimate_ms": sequential_ms,
            "speedup": round(sequential_ms / total_ms, 2) if total_ms else None,
        },
    }
