# AdRobot T3 — Keitaro Campaign Wrapper

Обёртка над Keitaro для создания и редактирования рекламных кампаний.

## Быстрый старт

```bash
# 1. Скопировать и заполнить .env
cp .env.example .env
# Вписать APP_KEITARO_API_KEY

# 2. Запустить
docker-compose up --build
```

Приложение доступно на `http://localhost`.

## Стек

- **Backend**: Python 3.12, FastAPI, SQLAlchemy (async), asyncpg, Alembic
- **Frontend**: Vue 3 (Composition API), Vite, axios
- **Infra**: Docker Compose, nginx (reverse proxy), PostgreSQL 16

## Архитектура (DDD)

```
backend/app/
├── domain/         # Models, Schemas, Services (бизнес-логика)
├── infrastructure/ # Keitaro API client (httpx)
└── presentation/   # FastAPI routers
```

## Функционал

### 1. Создаватор кампаний

Страница **Campaigns** → кнопка **+ New Campaign**.

Принимает:
- **Name** — название кампании
- **Geo** — гео-коды через запятую (AU, MX, RO)
- **Offer** — поиск с автокомплитом по офферам Keitaro

Создаёт кампанию в Keitaro с:
- Домен `in.posdk.xyz`, группа `FORTESTS`, источник `FORTESTS`
- **Flow 1**: фильтр по стране → redirect на Google
- **Flow 2**: fallback → выбранный оффер (100%)

### 2. Редактор кампании

Страница **Campaigns** → кнопка **Streams** у нужной кампании.

- **FETCH STREAMS FROM KT** — загрузить потоки из Keitaro
- **VIEW IN KT** — открыть кампанию в админке Keitaro
- Потоки без офферов отображаются как строка без деталей
- Потоки с офферами — таблица с весами и действиями:

| Действие | Описание |
|---|---|
| **ADD** | Добавить оффер (поиск с автокомплитом), веса пересчитываются поровну |
| **REMOVE** | Удалить оффер (share → 0%, серый, кнопка BACK) |
| **BACK** | Восстановить удалённый оффер |
| **PIN** | Зафиксировать вес — при пересчёте он не меняется |
| **PUSH TO KT** | Опубликовать изменения в Keitaro |
| **CANCEL** | Откатить все неопубликованные изменения |

Жёлтый фон потока = есть неопубликованные изменения.

При синхронизации: если оффер удалён в Keitaro вручную — он отображается серым с кнопкой BACK.

### 3. Офферы

Страница **Offers** — список всех офферов из Keitaro с реактивным поиском.

## API

```
POST /api/campaigns                                — создать кампанию
GET  /api/editor/campaigns                         — список кампаний
GET  /api/editor/campaigns/{id}/streams            — потоки (sync с Keitaro)
POST /api/editor/streams/{id}/offers               — добавить оффер
DELETE /api/editor/streams/{id}/offers/{offer_id}   — удалить оффер
POST /api/editor/streams/{id}/offers/{id}/restore  — восстановить оффер
PUT  /api/editor/streams/{id}/offers/{offer_id}    — пин веса
DELETE /api/editor/streams/{id}/offers/{id}/pin    — убрать пин
POST /api/editor/streams/{id}/publish              — push в Keitaro
POST /api/editor/streams/{id}/cancel               — откат
GET  /api/offers/search?q=...                      — поиск офферов
```

## Миграции

Таблицы создаются автоматически при старте backend (lifespan event).

Для ручного управления:
```bash
docker-compose exec backend alembic revision --autogenerate -m "description"
docker-compose exec backend alembic upgrade head
```

## Тесты

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

32 теста: создание кампаний, редактор (sync, add, remove, restore, pin, publish, cancel), поиск офферов, пересчёт весов.

## Конфигурация

Через переменные окружения (файл `.env`):

| Переменная | Описание |
|---|---|
| `APP_KEITARO_API_KEY` | API ключ Keitaro (обязательно) |
| `APP_KEITARO_BASE_URL` | URL Keitaro API |
| `APP_KEITARO_DOMAIN_ID` | ID домена |
| `APP_KEITARO_GROUP_ID` | ID группы |
| `APP_KEITARO_TRAFFIC_SOURCE_ID` | ID источника трафика |
