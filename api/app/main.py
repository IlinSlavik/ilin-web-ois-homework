from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="WEB-ОИС API",
    description="API студенческой афиши мероприятий",
    version="0.1.0",
)

EVENTS = [
    {"id": 1, "title": "Как устроен поиск Яндекса", "club": "IT-клуб", "room": "Аудитория 203"},
    {"id": 2, "title": "Турнир по шахматам", "club": "Шахматный клуб", "room": "Аудитория 311"},
]

CLUBS = [
    {"id": 1, "name": "IT-клуб", "description": "Встречи о программировании и технологиях"},
    {"id": 2, "name": "Шахматный клуб", "description": "Тренировки и турниры по шахматам"},
    {"id": 3, "name": "Киноклуб", "description": "Просмотры и обсуждения фильмов"},
]

ROOMS = [
    {"id": 203, "name": "Аудитория 203", "building": "Главный корпус", "capacity": 30},
    {"id": 311, "name": "Аудитория 311", "building": "Главный корпус", "capacity": 24},
    {"id": 105, "name": "Лекционный зал 105", "building": "Второй корпус", "capacity": 80},
]


@app.get("/api/health", summary="Проверка доступности API")
def health():
    return {"status": "ok"}


@app.get("/api/events", summary="Получить список мероприятий")
def list_events():
    return EVENTS


@app.get("/api/events/{event_id}", summary="Получить мероприятие")
def get_event(event_id: int):
    for event in EVENTS:
        if event["id"] == event_id:
            return event
    raise HTTPException(status_code=404, detail="Мероприятие не найдено")


@app.get("/api/clubs", summary="Получить список клубов")
def list_clubs():
    """Возвращает справочник клубов. Данные хранятся в памяти процесса."""
    return CLUBS


@app.get("/api/clubs/{club_id}", summary="Получить клуб по идентификатору")
def get_club(club_id: int):
    """Возвращает клуб или 404, если клуба с таким ID нет.

    Тип int также обеспечивает ответ 422 для некорректного ID, например /api/clubs/abc.
    """
    for club in CLUBS:
        if club["id"] == club_id:
            return club
    raise HTTPException(status_code=404, detail="Клуб с указанным идентификатором не найден")


@app.get("/api/rooms", summary="Получить список аудиторий")
def list_rooms():
    """Возвращает аудитории с идентификатором, названием, корпусом и вместимостью."""
    return ROOMS
