from fastapi import APIRouter
from sqlalchemy import select

from app.auth import CurrentUser
from app.db import SessionDep
from app.models import Event, Registration, Room
from app.schemas import MyRegistrationRead

router = APIRouter(prefix="/api/me", tags=["Личный кабинет"])


@router.get("/registrations", response_model=list[MyRegistrationRead], summary="Мои активные записи")
def my_registrations(user: CurrentUser, session: SessionDep):
    rows = session.execute(
        select(Event.id, Event.title, Event.starts_at, Room.name)
        .join(Registration, Registration.event_id == Event.id)
        .join(Room, Room.id == Event.room_id)
        .where(Registration.user_id == user.id, Registration.status == "active")
        .order_by(Event.starts_at, Event.id)
    ).all()
    return [
        {"event_id": event_id, "title": title, "starts_at": starts_at, "room_name": room_name}
        for event_id, title, starts_at, room_name in rows
    ]
