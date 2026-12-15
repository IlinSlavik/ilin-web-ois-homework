import asyncio
import json
import logging
from dataclasses import dataclass, field

import psycopg
from sqlalchemy import func, make_url, select
from sqlalchemy.orm import Session

from app.db import DATABASE_URL
from app.models import Event, Registration

CHANNEL = "seats"
logger = logging.getLogger("app.live")
LISTEN_DSN = make_url(DATABASE_URL).set(drivername="postgresql").render_as_string(hide_password=False)

FREE_SEATS = Event.capacity - (
    select(func.count(Registration.id))
    .where(Registration.event_id == Event.id, Registration.status == "active")
    .correlate(Event)
    .scalar_subquery()
)


def notify_seats(session: Session, event_id: int) -> None:
    """Publish the new public state in the same DB transaction as the mutation."""
    row = session.execute(select(Event.status, FREE_SEATS).where(Event.id == event_id)).one_or_none()
    if row is None:
        return
    status, free_seats = row
    payload = json.dumps({
        "event_id": event_id,
        "free_seats": max(int(free_seats), 0) if status == "published" else 0,
        "status": status,
    })
    # pg_notify is transactional: subscribers receive it only after this transaction commits.
    session.execute(select(func.pg_notify(CHANNEL, payload)))


def seats_snapshot(session: Session) -> list[dict]:
    rows = session.execute(
        select(Event.id, FREE_SEATS, Event.status)
    ).all()
    return [
        {"event_id": event_id, "free_seats": max(int(free), 0) if status == "published" else 0, "status": status}
        for event_id, free, status in rows
    ]


@dataclass(eq=False)
class Subscription:
    queue: asyncio.Queue[str] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
    dropped: bool = False


class SeatsHub:
    def __init__(self) -> None:
        self._subscriptions: set[Subscription] = set()

    @property
    def size(self) -> int:
        return len(self._subscriptions)

    def subscribe(self) -> Subscription:
        subscription = Subscription()
        self._subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._subscriptions.discard(subscription)

    def publish(self, payload: str) -> None:
        for subscription in list(self._subscriptions):
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscriptions.discard(subscription)

    async def listen(self) -> None:
        """One LISTEN connection per API process; reconnect after transient DB errors."""
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(LISTEN_DSN, autocommit=True) as conn:
                    await conn.execute(f"LISTEN {CHANNEL}")
                    logger.info("live: listening on %s", CHANNEL)
                    async for notification in conn.notifies():
                        self.publish(notification.payload)
            except psycopg.OperationalError as exc:
                logger.warning("live: database connection lost (%s), retry in 2s", exc)
                await asyncio.sleep(2)


class ViewersHub:
    """In-process viewer counter. It intentionally is not shared across workers."""

    def __init__(self) -> None:
        self._subscriptions: dict[int, set[Subscription]] = {}

    def count(self, event_id: int) -> int:
        return len(self._subscriptions.get(event_id, set()))

    def _publish_count(self, event_id: int, count: int, exclude: Subscription | None = None) -> None:
        payload = json.dumps({"event_id": event_id, "count": count})
        dropped = False
        for subscription in list(self._subscriptions.get(event_id, set())):
            if subscription is exclude:
                continue
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscriptions[event_id].discard(subscription)
                dropped = True
        if dropped:
            # Remaining viewers must see the lower count after stale queues are removed.
            corrected = json.dumps({"event_id": event_id, "count": self.count(event_id)})
            for subscription in list(self._subscriptions.get(event_id, set())):
                try:
                    subscription.queue.put_nowait(corrected)
                except asyncio.QueueFull:
                    subscription.dropped = True
                    self._subscriptions[event_id].discard(subscription)

    def subscribe(self, event_id: int) -> tuple[Subscription, int]:
        subscription = Subscription()
        self._subscriptions.setdefault(event_id, set()).add(subscription)
        count = self.count(event_id)
        self._publish_count(event_id, count, exclude=subscription)
        return subscription, count

    def unsubscribe(self, event_id: int, subscription: Subscription) -> int:
        subscriptions = self._subscriptions.get(event_id)
        if subscriptions is not None:
            subscriptions.discard(subscription)
            if not subscriptions:
                self._subscriptions.pop(event_id, None)
        count = self.count(event_id)
        self._publish_count(event_id, count)
        return count


hub = SeatsHub()
viewers_hub = ViewersHub()
