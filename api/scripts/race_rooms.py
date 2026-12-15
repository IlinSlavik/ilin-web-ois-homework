"""Three simultaneous attempts to reserve the same room and time slot.

Run against a migrated and seeded local stack:
    docker compose exec api python scripts/race_rooms.py
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import threading
import urllib.error
import urllib.request

API = "http://localhost:8000/api/events"
START = (datetime.now(timezone.utc) + timedelta(days=30)).replace(minute=0, second=0, microsecond=0)
BARRIER = threading.Barrier(3)


def create_event(number: int) -> tuple[int, str]:
    payload = {
        "title": f"Проверка гонки аудитории {number}",
        "description": "Одновременное создание для проверки EXCLUDE constraint",
        "club_id": 1,
        "room_id": 3,
        "starts_at": START.isoformat(),
        "ends_at": (START + timedelta(hours=2)).isoformat(),
        "capacity": 10,
    }
    request = urllib.request.Request(
        API,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    BARRIER.wait()
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


def main() -> None:
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(create_event, range(1, 4)))
    for index, (code, body) in enumerate(results, start=1):
        print(f"Запрос {index}: HTTP {code}: {body}")


if __name__ == "__main__":
    main()
