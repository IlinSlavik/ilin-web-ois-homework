from fastapi import APIRouter
from sqlalchemy import select

from app.auth import CurrentUser
from app.db import SessionDep
from app.models import Club, Event, Registration, Room
from app.schemas import MyRegistration

router = APIRouter(prefix="/api/me", tags=["Личный кабинет"])


@router.get("/registrations", response_model=list[MyRegistration], summary="Мои активные записи")
def my_registrations(user: CurrentUser, session: SessionDep):
    rows = session.execute(
        select(Registration.id, Event, Club, Room)
        .join(Event, Event.id == Registration.event_id)
        .join(Club, Club.id == Event.club_id)
        .join(Room, Room.id == Event.room_id)
        .where(Registration.user_id == user.id, Registration.status == "active")
        .order_by(Event.starts_at, Event.id)
    ).all()
    return [
        {
            "registration_id": registration_id,
            "event_id": event.id,
            "title": event.title,
            "starts_at": event.starts_at,
            "ends_at": event.ends_at,
            "club": club,
            "room": room,
        }
        for registration_id, event, club, room in rows
    ]
