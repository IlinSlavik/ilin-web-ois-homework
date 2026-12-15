from fastapi import APIRouter, HTTPException, Response, status

from app import storage
from app.schemas import Club, ClubCreate, ClubUpdate, ErrorResponse, Room

router = APIRouter(prefix="/api", tags=["Справочники"])

ERROR_422 = {422: {"model": ErrorResponse, "description": "Ошибка проверки входных данных"}}
ERROR_404 = {404: {"model": ErrorResponse, "description": "Клуб не найден"}}
ERROR_409_DUPLICATE = {409: {"model": ErrorResponse, "description": "Клуб с таким названием уже существует"}}


def _normalized_name(name: str) -> str:
    return name.strip().casefold()


def _ensure_unique_name(name: str, exclude_id: int | None = None) -> None:
    normalized = _normalized_name(name)
    for club in storage.CLUBS.values():
        if club["id"] != exclude_id and _normalized_name(club["name"]) == normalized:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Клуб с таким названием уже существует",
            )


@router.get(
    "/clubs",
    response_model=list[Club],
    summary="Список клубов",
    description="Возвращает все клубы, доступные в справочнике.",
)
def list_clubs():
    return list(storage.CLUBS.values())


@router.get(
    "/clubs/{club_id}",
    response_model=Club,
    responses={**ERROR_404, **ERROR_422},
    summary="Получить клуб",
    description="Возвращает один клуб по числовому идентификатору.",
)
def get_club(club_id: int):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


@router.post(
    "/clubs",
    response_model=Club,
    status_code=status.HTTP_201_CREATED,
    responses={**ERROR_409_DUPLICATE, **ERROR_422},
    summary="Создать клуб",
    description="Создаёт клуб. Название от 2 до 100 символов; пробелы по краям удаляются.",
)
def create_club(payload: ClubCreate):
    _ensure_unique_name(payload.name)
    club_id = max(storage.CLUBS, default=0) + 1
    club = {"id": club_id, "name": payload.name}
    storage.CLUBS[club_id] = club
    return club


@router.patch(
    "/clubs/{club_id}",
    response_model=Club,
    responses={**ERROR_404, **ERROR_409_DUPLICATE, **ERROR_422},
    summary="Переименовать клуб",
    description="Меняет название клуба, не меняя его идентификатор.",
)
def update_club(club_id: int, payload: ClubUpdate):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    _ensure_unique_name(payload.name, exclude_id=club_id)
    club["name"] = payload.name
    return club


@router.delete(
    "/clubs/{club_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **ERROR_404,
        409: {"model": ErrorResponse, "description": "Нельзя удалить клуб, пока у него есть мероприятия"},
        **ERROR_422,
    },
    summary="Удалить клуб",
    description="Удаляет клуб, только если к нему не привязаны мероприятия.",
)
def delete_club(club_id: int):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    event_count = sum(1 for event in storage.EVENTS.values() if event["club_id"] == club_id)
    if event_count:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail=f"Нельзя удалить клуб: к нему привязано мероприятий: {event_count}",
        )
    del storage.CLUBS[club_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/rooms",
    response_model=list[Room],
    summary="Список аудиторий",
    description="Возвращает аудитории с названием, корпусом и вместимостью.",
)
def list_rooms():
    return list(storage.ROOMS.values())
