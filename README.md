# 📚 Каталог книг

[![CI](https://github.com/OWNER/books-catalog/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/books-catalog/actions/workflows/ci.yml)
[![CD](https://github.com/OWNER/books-catalog/actions/workflows/cd.yml/badge.svg)](https://github.com/OWNER/books-catalog/actions/workflows/cd.yml)

> После создания репозитория замените `OWNER` в ссылках и бейджах выше на ваш логин GitHub.

Веб-приложение «Каталог книг»: библиотека с рейтингами и рецензиями. Итоговый проект курса
«Технологии разработки программного обеспечения».

**Возможности:** каталог книг с поиском, фильтрами по году и автору, сортировкой (в т. ч. по
рейтингу) и пагинацией; карточка книги со средним рейтингом и рецензиями; добавление и
редактирование книг, авторов и рецензий; лёгкий веб-интерфейс и документированный REST API.

## Стек

- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2.x, psycopg 3
- **База данных:** PostgreSQL 16
- **Миграции:** Alembic (версионные файлы)
- **Тесты:** pytest + httpx (против настоящего PostgreSQL)
- **Линтер:** ruff
- **CI/CD:** GitHub Actions, Docker-образ публикуется в GHCR
- **Frontend:** статические HTML/CSS/JS без сборки, раздаются самим FastAPI

## Быстрый старт

### Вариант A: всё в Docker

```bash
cp .env.example .env        # Windows: copy .env.example .env
docker compose up -d --build
```

Приложение: <http://localhost:8000> (миграции применяются автоматически при старте контейнера).
Заполнить тестовыми данными:

```bash
docker compose exec app python -m app.seed
```

### Вариант B: локальная разработка

```bash
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # Linux/macOS
pip install -r requirements-dev.txt

cp .env.example .env             # настройки подключения
docker compose up -d db          # только PostgreSQL

alembic upgrade head             # развернуть схему на пустой БД
python -m app.seed               # тестовые данные (опционально)
uvicorn app.main:app --reload    # http://localhost:8000
```

Интерфейс: <http://localhost:8000>, Swagger: <http://localhost:8000/docs>.

## Хранилище и модель данных

Выбрана **PostgreSQL** — реляционная СУБД: предметная область состоит из сущностей с жёсткими
связями (книги ↔ авторы «многие-ко-многим», рецензии → книги), и целостность ссылок и допустимых
значений должна гарантироваться самим хранилищем, а не только кодом. Сущности: `authors`,
`books`, связующая таблица `book_authors`, `reviews` (у книги много рецензий, оценка 1–5).
Ограничения на уровне БД: `NOT NULL` (обязательные поля), `UNIQUE` (имя автора, ISBN),
`CHECK` (оценка 1–5, год издания 1450–2100), внешние ключи (`reviews.book_id` → `books.id`
с `ON DELETE CASCADE`; `book_authors.author_id` → `authors.id` с `ON DELETE RESTRICT`).
Правила, которые СУБД выразить не может (например, «у книги хотя бы один автор» и существование
указанных авторов), проверяются в коде приложения. Данные сохраняются между перезапусками
в томе Docker (`pgdata`) / кластере PostgreSQL.

### Ограничения предметной области

| Правило | Где обеспечивается |
|---|---|
| Обязательные поля (название, год, имя автора, имя рецензента, оценка, текст) | `NOT NULL` в БД + Pydantic |
| Уникальность имени автора, ISBN | `UNIQUE` в БД → HTTP 409 |
| Оценка рецензии 1–5 | `CHECK ck_reviews_rating` в БД + Pydantic |
| Год издания 1450–2100 | `CHECK ck_books_publication_year` в БД + Pydantic |
| Рецензия ссылается на существующую книгу | `FOREIGN KEY` в БД |
| Удаление книги удаляет её рецензии | `ON DELETE CASCADE` в БД |
| Нельзя удалить автора, у которого есть книги | `ON DELETE RESTRICT` в БД + проверка в коде → HTTP 409 |
| У книги хотя бы один автор; указанные авторы существуют | код приложения → HTTP 422 |

### Индексы (помимо первичных ключей)

| Индекс | Под какой запрос создан |
|---|---|
| `ix_reviews_book_id` (`reviews.book_id`) | Выборка рецензий книги `GET /api/books/{id}/reviews` и агрегация среднего рейтинга/числа рецензий по `book_id` в списках книг (подзапрос `GROUP BY book_id`) |
| `ix_books_publication_year` (`books.publication_year`) | Фильтрация каталога по диапазону лет (`year_from`/`year_to`) и сортировка по году (`sort=year`/`-year`) |
| `uq_books_isbn` (уникальный, `books.isbn`) | Контроль уникальности ISBN и поиск книги по ISBN |

## Миграции

Схема развивается упорядоченными версионными файлами Alembic в `alembic/versions/`:

1. `0001_initial_catalog` — авторы, книги, связь «многие-ко-многим»;
2. `0002_reviews` — рецензии с оценкой (функциональность рейтингов);
3. `0003_indexes_and_isbn` — ISBN и индексы под запросы каталога.

```bash
alembic upgrade head     # развернуть схему на пустой БД одной командой
alembic history          # история версий
alembic downgrade -1     # откатить последнюю миграцию
```

## REST API

Базовый префикс `/api`. Ответы — JSON. Списки отдают пагинацию
(`page`, `size`, `total`, `pages`, `items`).

| Метод и путь | Описание | Успех |
|---|---|---|
| `GET /api/books` | Список книг: `q` (поиск по названию), `author_id`, `year_from`, `year_to`, `sort` (`title`, `-title`, `year`, `-year`, `rating`, `-rating`), `page`, `size` | 200 |
| `GET /api/books/{id}` | Книга с авторами, средним рейтингом и числом рецензий | 200 |
| `POST /api/books` | Создать книгу (с привязкой авторов) | 201 |
| `PATCH /api/books/{id}` | Частично обновить книгу (в т. ч. заменить авторов) | 200 |
| `DELETE /api/books/{id}` | Удалить книгу вместе с рецензиями | 204 |
| `GET /api/authors` | Список авторов (`q`, `page`, `size`), с числом книг | 200 |
| `POST /api/authors` | Создать автора | 201 |
| `GET /api/authors/{id}` | Автор | 200 |
| `PATCH /api/authors/{id}` | Обновить автора | 200 |
| `DELETE /api/authors/{id}` | Удалить автора (если нет книг) | 204 |
| `GET /api/books/{id}/reviews` | Рецензии книги, новые сверху, с пагинацией | 200 |
| `POST /api/books/{id}/reviews` | Добавить рецензию (оценка 1–5) | 201 |
| `PATCH /api/reviews/{id}` | Обновить рецензию | 200 |
| `DELETE /api/reviews/{id}` | Удалить рецензию | 204 |
| `GET /api/health` | Проверка живости | 200 |

Ошибки: `404` — сущность не найдена; `409` — конфликт уникальности (ISBN, имя автора) или
удаление автора с книгами; `422` — нарушение валидации (пустые поля, оценка вне 1–5, год вне
диапазона, несуществующие авторы).

Пример создания книги:

```bash
curl -X POST http://localhost:8000/api/books \
  -H "Content-Type: application/json" \
  -d '{"title": "Новая книга", "publication_year": 2024, "author_ids": [1]}'
```

### Архитектура: роутеры → сервисы → репозитории

Код разбит на слои: **роутеры** (только HTTP: приём параметров, коды ответов) →
**сервисы** (бизнес-правила, транзакции, доменные ошибки) → **репозитории**
(запросы SQLAlchemy, без бизнес-логики). Сервисы не зависят от FastAPI: они бросают
`NotFoundError` / `ConflictError` / `BusinessRuleError`, а централизованный обработчик
в `app/main.py` отображает их в HTTP 404 / 409 / 422. Сервисный слой покрыт отдельными
тестами (`tests/test_services.py`).

### Почему синхронный стек

FastAPI поддерживает оба режима: обычные `def`-эндпоинты выполняются в пуле потоков (anyio)
и не блокируют event loop. Для CRUD-каталога с миллисекундными запросами к БД этого достаточно;
async даёт выигрыш при тысячах одновременных соединений с долгим I/O-ожиданием. Стек
последовательно синхронный (psycopg3 → SQLAlchemy `Session` → сервисы), что исключает
блокировку event loop и упрощает тесты и отладку. Переход на `AsyncSession` — возможное
направление развития без изменения контрактов API.

### Пагинация, N+1 и атомарность

- Все списки отдают страницы (`page`/`size`) и общее число записей.
- Проблема N+1 исключена: авторы страницы книг загружаются одним запросом `selectinload`,
  средний рейтинг и число рецензий считаются одним агрегирующим подзапросом
  (`GROUP BY book_id`), присоединённым к странице; число книг автора — аналогичным подзапросом.
- Операции над несколькими записями атомарны: создание книги со связями авторов, замена
  авторов, удаление книги с рецензиями выполняются в одной транзакции (один `COMMIT`);
  каскадное удаление рецензий дополнительно гарантируется `ON DELETE CASCADE` на уровне БД.
  Seed-скрипт также заполняет БД одной транзакцией.

## Seed

```bash
python -m app.seed           # 10 авторов, 13 книг, 27 рецензий (если БД пуста)
python -m app.seed --reset   # очистить таблицы и заполнить заново
```

## Тесты

58 тестов: CRUD всех сущностей, пагинация/поиск/фильтры/сортировка, HTTP-статусы, средний
рейтинг, сервисный слой напрямую (бизнес-правила и доменные ошибки), логирование и отдельные
проверки ограничений **на уровне самой БД** (CHECK, UNIQUE, FK, RESTRICT, CASCADE) сырыми
SQL-запросами в обход API.

```bash
docker compose up -d db      # нужен PostgreSQL (локально или в CI)
pytest tests -v
```

Тесты автоматически создают базу `books_catalog_test`, накатывают на неё миграции и изолируют
каждый тест транзакцией с откатом. В CI используется service-контейнер `postgres:16` — тот же
тип СУБД, что и в продакшене.

## Логирование

Логи пишутся в консоль (stdout) — их собирает Docker (`docker compose logs -f app`) —
и параллельно в файл `logs/app.log` **с ротацией**: при достижении `LOG_FILE_MAX_BYTES`
(по умолчанию 5 МБ) файл переименовывается в `app.log.1`, `app.log.2` …; хранится не более
`LOG_FILE_BACKUP_COUNT` копий (по умолчанию 5). В Docker каталог `./logs` примонтирован
в контейнер, поэтому файловые логи доступны на хосте. Пустое значение `LOG_FILE` отключает
файловый лог. Формат: `время уровень логгер: сообщение`.

Что логируется:

- запуск/остановка приложения (lifespan) и HTTP-доступы (uvicorn access log);
- изменения данных в сервисах — INFO: «Книга создана: id=… title=…», «Автор удалён: id=…» и т. п.;
- доменные ошибки — WARNING с методом, путём и статусом:
  `GET /api/books/999999 -> 404: Книга не найдена`;
- SQL-запросы SQLAlchemy — при `SQL_ECHO=true` (режим отладки).

Настройка через переменные окружения: `LOG_LEVEL` (DEBUG/INFO/WARNING/ERROR, по умолчанию
INFO), `SQL_ECHO` (по умолчанию false), `LOG_FILE`, `LOG_FILE_MAX_BYTES`,
`LOG_FILE_BACKUP_COUNT`. Секреты (пароли, строки подключения) в логи не пишутся.

## CI/CD

- **CI** (`.github/workflows/ci.yml`) — на каждый `push` и `pull_request`:
  установка зависимостей → линтер `ruff` (проверки + форматирование) → развёртывание схемы
  `alembic upgrade head` на **чистой** БД `postgres:16` (service-контейнер) → `pytest`.
- **CD** (`.github/workflows/cd.yml`) — после успешного CI на ветке `main` (при слиянии в
  основную ветку): сборка Docker-образа → публикация релиз-артефакта в GHCR
  (`ghcr.io/<owner>/books-catalog:latest` и `:sha-<коммит>`) → создание GitHub Release
  с инструкцией по запуску. **Изменения схемы применяются при старте контейнера**:
  `CMD` Dockerfile выполняет `alembic upgrade head` перед запуском uvicorn.
- **Секреты:** используется только встроенный `GITHUB_TOKEN` (защищённое хранилище GitHub
  Secrets); внешних секретов не требуется, в репозитории секретов нет.

Запуск опубликованного релиза:

```bash
docker run -d -p 8000:8000 \
  -e DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME" \
  ghcr.io/<owner>/books-catalog:latest
```

## Конфигурация

Секреты и строки подключения — только в переменных окружения (шаблон `.env.example`):

| Переменная | Назначение | Пример |
|---|---|---|
| `DATABASE_URL` | Подключение приложения (SQLAlchemy + psycopg3) | `postgresql+psycopg://books:books@localhost:5432/books_catalog` |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | Параметры контейнера PostgreSQL в docker compose | `books` / `books` / `books_catalog` |
| `LOG_LEVEL` | Уровень логирования приложения | `INFO` |
| `SQL_ECHO` | Логировать SQL-запросы SQLAlchemy | `false` |
| `LOG_FILE` | Файл лога с ротацией (пусто — отключить) | `logs/app.log` |
| `LOG_FILE_MAX_BYTES` | Размер файла до ротации, байт | `5000000` |
| `LOG_FILE_BACKUP_COUNT` | Число резервных копий лога | `5` |

## Структура проекта

```
app/
  main.py            # сборка FastAPI, раздача статики, маппинг доменных ошибок в HTTP
  config.py          # настройки из переменных окружения
  db.py              # engine, сессии, базовый класс моделей
  deps.py            # DI: сессия БД и сервисы (Annotated)
  exceptions.py      # доменные ошибки: NotFoundError, ConflictError, BusinessRuleError
  logging_config.py  # настройка логирования (консоль + файл с ротацией)
  models/            # SQLAlchemy-модели: Author, Book, Review
  schemas/           # Pydantic-схемы запросов/ответов, Page[T]
  repositories/      # доступ к данным: запросы SQLAlchemy
  services/          # бизнес-правила и транзакции
  routers/           # тонкие HTTP-эндпоинты: books, authors, reviews
  seed.py            # заполнение тестовыми данными
  static/            # веб-интерфейс (HTML/CSS/JS)
alembic/versions/    # версионные миграции (0001–0003)
tests/               # pytest: API, сервисы, ограничения БД
.github/workflows/   # ci.yml, cd.yml
Dockerfile           # образ приложения (миграции при старте)
docker-compose.yml   # PostgreSQL + приложение
requirements.txt     # зафиксированные версии зависимостей
requirements-dev.txt # + инструменты разработки и тестов
```
