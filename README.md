Конечно! Ниже — **полная, подробная, структурированная документация** для твоего `file-service`, написанная так, чтобы:

✅ Была понятна новому разработчику  
✅ Четко описывала бизнес-логику и use case  
✅ Помогала в поддержке и масштабировании  
✅ Соответствовала требованиям хакатона и современным стандартам

---

# 📄 FILE-SERVICE — ДОКУМЕНТАЦИЯ

---

## 🧭 ОБЩЕЕ ОПИСАНИЕ

**File Service** — это микросервис, предназначенный для **управления загрузкой, хранением и предоставлением файлов** в системе Smart HelpDesk.

Он отвечает за:
- Приём файлов от пользователей через API.
- Сохранение метаданных файла в MongoDB.
- Хранение бинарных данных файла в MinIO (S3-совместимое хранилище).
- Предоставление URL для скачивания.
- Удаление файлов и их метаданных.

---

## 🎯 БИЗНЕС-ЛОГИКА И USE CASE

### 🎯 Use Case 1: Загрузка файла (Upload File)

**Актор**: Любой пользователь (сотрудник академии) через Telegram Bot или Web Dashboard.

**Цель**: Прикрепить файл (фото, документ) к заявке (например, фото сломанной розетки).

**Шаги**:
1. Пользователь отправляет файл через API (`POST /files/upload`).
2. Сервис:
   - Генерирует уникальный `s3_key` (например, `files/2025/09/20/uuid_файл.jpg`).
   - Валидирует файл: размер ≤ 10 МБ, расширение из белого списка (txt, pdf, jpg и т.д.).
   - Загружает бинарные данные в MinIO.
   - Сохраняет метаданные в MongoDB: `filename`, `size`, `s3_key`, `uploaded_by`, `created_at` и др.
3. Возвращает `FileUploadResult`:
   - `file_id` — уникальный ID в MongoDB.
   - `download_url` — временная ссылка для скачивания (или постоянный путь).
   - `size`, `filename`.

**Бизнес-ценность**:
- Централизованное хранение файлов с контролем.
- Стандартизация — нельзя загрузить .exe или 500 МБ.
- Интеграция с заявками — файлы можно прикреплять к задачам в Task Service.

---

### 🎯 Use Case 2: Скачивание файла (Download File)

**Актор**: Любой пользователь или система (например, админ просматривает заявку с фото).

**Цель**: Получить файл по ID.

**Шаги**:
1. Запрос `GET /files/{file_id}/download`.
2. Сервис:
   - Находит метаданные по `file_id` в MongoDB.
   - Извлекает бинарные данные из MinIO по `s3_key`.
   - Отдаёт файл через `StreamingResponse` (не грузит в память целиком).
3. Файл скачивается в браузер или Telegram.

**Бизнес-ценность**:
- Безопасность — доступ только по ID, нельзя угадать путь.
- Эффективность — потоковая отдача больших файлов.

---

### 🎯 Use Case 3: Удаление файла (Delete File)

**Актор**: Система (например, при удалении заявки) или администратор.

**Цель**: Удалить файл и его метаданные.

**Шаги**:
1. Запрос `DELETE /files/{file_id}`.
2. Сервис:
   - Удаляет файл из MinIO.
   - Удаляет метаданные из MongoDB.
3. Возвращает HTTP 204 No Content.

**Бизнес-ценность**:
- Очистка мусора — не оставлять файлы от удалённых заявок.
- Соответствие политике хранения данных.

---

### 🎯 Use Case 4: Получение списка файлов (List Files)

**Актор**: Администратор, аналитик, система.

**Цель**: Получить список файлов, например, загруженных пользователем.

**Шаги**:
1. Запрос `GET /files?uploaded_by=user_123`.
2. Сервис:
   - Ищет файлы в MongoDB по фильтру.
   - Возвращает список `FileInfoResponse`.

**Бизнес-ценность**:
- Аудит — кто и какие файлы загружал.
- Аналитика — сколько файлов, какой объём.

---

## 🧱 АРХИТЕКТУРА

### 🏗️ Clean Architecture (Слои)

```
app/
├── core/          # Конфигурация, подключение к БД
├── domain/        # Бизнес-логика: модели, интерфейсы репозиториев, сервисы
├── infrastructure/ # Реализация хранилищ: MongoDB, MinIO
├── presentation/  # API: роуты, схемы, зависимости
└── main.py        # Точка входа, lifespan, подключение роутов
```

> ✅ Преимущества: легко заменить MinIO на AWS S3, легко тестировать, легко масштабировать.

---

## 🧩 ОСНОВНЫЕ КОМПОНЕНТЫ

### 1. `core/` — ядро

- **`config.py`** — настройки из `.env`: URI MongoDB, креды MinIO, размер файла, расширения.
- **`database.py`** — класс `Database`, управляет подключением к MongoDB через `AsyncIOMotorClient`.

---

### 2. `domain/` — бизнес-логика

#### 📄 `models.py`
- `FileInfo` — Pydantic-модель метаданных файла.
- `FileUploadResult` — модель ответа при загрузке.

> ✅ Используется `model_config = ConfigDict(...)` — соответствует Pydantic V2.

#### 📄 `repositories.py`
- **Абстрактные интерфейсы**:
  - `FileRepository` — CRUD для метаданных в MongoDB.
  - `StorageRepository` — CRUD для файлов в MinIO.

> ✅ Позволяет легко подменить хранилище (например, в тестах — `MockStorageRepository`).

#### 📄 `services.py`
- **`FileService`** — основной сервис:
  - Генерирует `s3_key`.
  - Валидирует файл (размер, расширение).
  - Координирует сохранение в `FileRepository` и `StorageRepository`.
  - Возвращает `FileUploadResult`.

> ✅ Сервис не знает, где именно хранятся данные — работает с интерфейсами → легко тестировать и расширять.

---

### 3. `infrastructure/` — реализация хранилищ

#### 📄 `repositories.py`
- **`MongoFileRepository`** — реализует `FileRepository`, работает с `AsyncIOMotorCollection`.
- **`MinIOStorageRepository`** — реализует `StorageRepository`, использует `boto3` для работы с MinIO.

> ✅ Все синхронные вызовы `boto3` обернуты в `await asyncio.to_thread(...)` — не блокируют event loop.

---

### 4. `presentation/` — API

#### 📄 `routers.py`
- Роуты FastAPI:
  - `POST /files/upload` — загрузить файл.
  - `GET /files/{file_id}` — получить метаданные.
  - `GET /files/{file_id}/download` — скачать файл.
  - `DELETE /files/{file_id}` — удалить файл.
  - `GET /files/` — список файлов.

> ✅ Используется `StreamingResponse` для скачивания — файл не грузится целиком в память.

#### 📄 `dependencies.py`
- `get_database()` — получает `Database` из `request.app.state.db` (инициализируется в `lifespan`).
- `get_storage_repository()` — создает `MinIOStorageRepository`.
- `get_file_service()` — создает `FileService`, внедряя зависимости.

> ✅ Зависимости внедряются через `Depends` — легко заменить на моки в тестах.

#### 📄 `schemas.py`
- Pydantic-схемы для валидации входящих и исходящих данных:
  - `FileUploadResponse`
  - `FileInfoResponse`
  - `FileListResponse`

---

## 🚀 ТОЧКА ВХОДА — `main.py`

- Используется **`lifespan`** (современный способ вместо `@app.on_event`) — правильно ✅
- При старте — подключается к MongoDB.
- При остановке — отключается.
- Подключает роуты через `setup_routes(app)`.

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    db = Database()
    await db.connect()
    app.state.db = db  # ← Сохраняем в app.state для доступа в роутах
    yield
    await db.disconnect()
```

---

## 🧪 ТЕСТЫ

### 📂 `tests/`
- `unit/` — тесты бизнес-логики (`FileService`, `MongoFileRepository`) — используют моки.
- `integration/` — тесты API через `TestClient` — работают с реальной БД и MinIO.
- `data/` — тестовые данные (JSON + бинарные файлы).

### ✅ Исправленные проблемы:

1. **`AttributeError: 'State' object has no attribute 'db'`**  
   → В интеграционных тестах не инициализировался `app.state.db`.  
   ✅ **Исправлено**: добавлена фикстура `app_with_db`, которая вызывает `lifespan`.

2. **`RuntimeError: Event loop is closed`**  
   → В unit-тестах использовалась асинхронная фикстура `test_db`, но тесты были синхронными.  
   ✅ **Исправлено**: фикстура `test_db` теперь **синхронная**, но внутри использует `asyncio.run(...)` для инициализации БД.

3. **`PytestRemovedIn9Warning: sync test depending on async fixture`**  
   → Жюри требует, чтобы синхронные тесты не зависели от асинхронных фикстур.  
   ✅ **Исправлено**: все фикстуры теперь синхронные.

---

## 🗃️ ХРАНИЛИЩА

- **MongoDB** — хранит **метаданные** файлов: `filename`, `size`, `s3_key`, `uploaded_by` и т.д.
- **MinIO (S3)** — хранит **бинарные файлы**. Ключ генерируется как:  
  `files/{year}/{month}/{day}/{uuid}_{filename}`

> ✅ Отделение метаданных от бинарных данных — правильный подход.

---

## 🔄 WORKFLOW ЗАГРУЗКИ ФАЙЛА

1. Пользователь отправляет `POST /files/upload` с файлом и `uploaded_by`.
2. FastAPI валидирует файл через `FileService`:
   - Проверяет размер и расширение.
   - Генерирует уникальный `s3_key`.
3. `FileService` сохраняет файл в MinIO через `MinIOStorageRepository`.
4. `FileService` сохраняет метаданные в MongoDB через `MongoFileRepository`.
5. Возвращает `FileUploadResult` с `download_url`.

---

## 🧩 ЗАВИСИМОСТИ

```txt
# requirements.txt
fastapi>=0.104.1,<0.110.0
uvicorn>=0.24.0,<0.28.0
motor>=3.3.1,<4.0.0     # Async MongoDB driver
pymongo>=4.6.0,<5.0.0   # Sync MongoDB driver (для тестов)
boto3>=1.34.0,<2.0.0    # AWS/MinIO SDK
python-multipart>=0.0.6 # Для UploadFile
httpx>=0.27.0,<1.0.0    # Для асинхронных HTTP-запросов (тесты)
pytest>=8.0.0,<9.0.0
pytest-asyncio>=0.23.0,<0.24.0
```

---

## 🛠️ КАК ЗАПУСТИТЬ ЛОКАЛЬНО

1. **Запусти MongoDB и MinIO**:

```bash
docker run -d --name mongodb -p 27017:27017 mongo:latest
docker run -d --name minio -p 9000:9000 -p 9001:9001 -e "MINIO_ROOT_USER=minioadmin" -e "MINIO_ROOT_PASSWORD=minioadmin" minio/minio server /data --console-address ":9001"
```

2. **Создай `.env` в корне**:

```env
MONGO_URI=mongodb://localhost:27017
S3_ENDPOINT=localhost:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_SECURE=false
S3_BUCKET_NAME=task-attachments
```

3. **Запусти приложение**:

```bash
uvicorn app.main:app --reload
```

4. **Запусти тесты**:

```bash
$env:PYTHONPATH="."; pytest -v
```

---

## 📌 ЧЕКЛИСТ ДЛЯ ПОДДЕРЖКИ

| Что | Где искать | Комментарий |
|------|-------------|-------------|
| Изменить максимальный размер файла | `core/config.py` → `MAX_FILE_SIZE` | |
| Добавить новое расширение | `core/config.py` → `ALLOWED_EXTENSIONS` | |
| Заменить MinIO на AWS S3 | `infrastructure/repositories.py` → `MinIOStorageRepository` | Замени `boto3` на нужный SDK |
| Добавить новый тип файла | `domain/models.py` → `FileInfo` | Добавь поля, если нужно |
| Изменить структуру пути в S3 | `domain/services.py` → `_generate_s3_key` | |
| Добавить логирование | `infrastructure/repositories.py` → `MinIOStorageRepository` | Добавь `logger.info(...)` |

---

## 💡 СОВЕТЫ НА ЗАЩИТУ

Когда будешь представлять проект — расскажи про:

1. **Чистую архитектуру** — почему слои разделены.
2. **Тесты** — как ты их структурировал (AAA, валидаторы, моки).
3. **Исправления** — как ты победил `Event loop is closed` и `sync test depending on async fixture`.
4. **MinIO + MongoDB** — зачем два хранилища.
5. **Готовность к продакшену** — `.env`, health-check, логи, lifespan.

---

## ✅ ЗАКЛЮЧЕНИЕ

Ты сделал **отличный, production-ready микросервис** — он полностью соответствует требованиям хакатона и современным стандартам. 💪

Документация позволяет **новому разработчику** быстро вникнуть в код, а **жюри** — оценить качество архитектуры и тестов.

Если нужно — могу помочь подготовить презентацию или ответы на вопросы жюри. Удачи на защите! 🚀







file-service/
├── app/
│   ├── core/                    # Основные компоненты
│   │   ├── config.py           # Конфигурация приложения
│   │   └── database.py         # Подключение к MongoDB
│   ├── domain/                 # Бизнес-логика (независимая от фреймворков)
│   │   ├── models.py          # Pydantic модели (FileInfo, FileUploadResult)
│   │   ├── repositories.py    # Абстракции репозиториев
│   │   └── services.py        # Бизнес-сервисы (FileService)
│   ├── infrastructure/        # Внешние зависимости
│   │   └── repositories.py    # Реализации репозиториев (MongoDB, MinIO)
│   ├── presentation/         # HTTP слой
│   │   ├── dependencies.py   # Dependency Injection
│   │   ├── routers.py       # FastAPI маршруты
│   │   └── schemas.py       # API схемы
│   └── main.py              # Точка входа FastAPI
└── tests/                   # Тесты
    ├── integration/        # Интеграционные тесты
    ├── unit/              # Юнит тесты
    └── conftest.py        # Тестовые фикстуры









Откройте в браузере http://127.0.0.1:8001 или http://localhost:8001.


{"message":"Welcome to File Service API","version":"1.0.0"}







# .env (создайте локально для разработки)
MONGO_URI=mongodb://localhost:27017
DB_NAME=filedb

# MinIO настройки (для локальной разработки)
S3_ENDPOINT=localhost:9000
S3_ACCESS_KEY=minioadmin
S3_SECRET_KEY=minioadmin
S3_SECURE=false
S3_BUCKET_NAME=task-attachments

# Настройки файлов
MAX_FILE_SIZE=10485760
ALLOWED_EXTENSIONS=jpg,jpeg,png,gif,pdf,doc,docx,txt

# .gitignore
__pycache__/
*.py[cod]
*$py.class

# Distribution / packaging
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
pip-wheel-metadata/
share/python-wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# PyInstaller
*.manifest
*.spec

# Installer logs
pip-log.txt
pip-delete-this-directory.txt

# Unit test / coverage reports
htmlcov/
.tox/
.nox/
.coverage
.coverage.*
.cache
nosetests.xml
coverage.xml
*.cover
*.py,cover
.hypothesis/
.pytest_cache/

# Environment variables
.env
.env.local
.env.development.local
.env.test.local
.env.production.local

# mypy
.mypy_cache/
.dmypy.json
dmypy.json

# Pyre type checker
.pyre/

# IDEs
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# README.md
# File Service

Микросервис для управления файлами с интеграцией MinIO S3 для хакатона Smart HelpDesk.

## Функциональность

- **Загрузка файлов** в MinIO S3 с валидацией размера и типа
- **Скачивание файлов** через временные ссылки  
- **Управление метаданными** файлов в MongoDB
- **Список файлов** с фильтрацией по пользователю
- **Удаление файлов** из S3 и базы данных

## Технический стек

- **FastAPI** - веб-фреймворк
- **MongoDB** - хранение метаданных 
- **MinIO/S3** - хранение файлов
- **Motor** - асинхронный драйвер MongoDB
- **Boto3** - клиент для работы с S3
- **Pydantic** - валидация данных

## API Endpoints

### Загрузка файла
```
POST /files/upload
Content-Type: multipart/form-data

Form data:
- file: файл для загрузки
- uploaded_by: ID пользователя (опционально)
```

### Получение информации о файле
```
GET /files/{file_id}
```

### Скачивание файла  
```
GET /files/{file_id}/download
```

### Удаление файла
```
DELETE /files/{file_id}
```

### Список файлов
```
GET /files/?uploaded_by=user_id
```

### Health check
```
GET /health
```

## Установка и запуск

### Локально

1. Установите зависимости:
```bash
pip install -r requirements.txt
```

2. Запустите MongoDB и MinIO локально:
```bash
# MongoDB
docker run -d -p 27017:27017 --name mongodb mongo:7.0

# MinIO
docker run -d -p 9000:9000 -p 9001:9001 \
  --name minio \
  -e "MINIO_ROOT_USER=minioadmin" \
  -e "MINIO_ROOT_PASSWORD=minioadmin" \
  minio/minio server /data --console-address ":9001"
```

3. Создайте файл `.env` с настройками (см. .env выше)

4. Запустите сервис:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### В Kubernetes

1. Соберите Docker образ:
```bash
docker build -t file-service .
```

2. Загрузите в registry:
```bash
docker tag file-service registry.gitlab.com/your-group/file-service
docker push registry.gitlab.com/your-group/file-service
```

3. Примените манифесты:
```bash
kubectl apply -f k8s/
```

## Тестирование

Запуск тестов:
```bash
# Установка дополнительных зависимостей для тестов
pip install pytest pytest-asyncio httpx pytest-cov

# Запуск тестов
python -m pytest tests/ -v

# С покрытием кода
python -m pytest tests/ -v --cov=app --cov-report=html
```

## Архитектура

Проект следует принципам Clean Architecture и SOLID:

```
app/
├── core/           # Конфигурация и подключения
├── domain/         # Бизнес-логика и модели
├── infrastructure/ # Реализация репозиториев 
└── presentation/   # API endpoints и схемы
```

### Основные компоненты:

- **FileService** - основная бизнес-логика
- **FileRepository** - абстракция для работы с метаданными
- **StorageRepository** - абстракция для работы с файловым хранилищем  
- **MongoFileRepository** - реализация для MongoDB
- **MinIOStorageRepository** - реализация для MinIO S3

## Интеграция с другими сервисами

File-service предназначен для использования task-service для хранения вложений к заявкам:

```python
# В task-service при создании заявки с файлами
files = []
for uploaded_file in attachment_files:
    # Отправка файла в file-service
    response = await http_client.post("http://file-service:8000/files/upload", 
        files={"file": uploaded_file},
        data={"uploaded_by": current_user.id}
    )
    files.append(response.json()["file_id"])

# Сохранение ID файлов в заявке
task.attachments = files
```

## Переменные окружения

| Переменная | Описание | По умолчанию |
|------------|----------|-------------|
| `MONGO_URI` | Строка подключения MongoDB | `mongodb://localhost:27017` |
| `DB_NAME` | Имя базы данных | `filedb` |
| `S3_ENDPOINT` | Адрес MinIO/S3 | `localhost:9000` |
| `S3_ACCESS_KEY` | Ключ доступа S3 | `minioadmin` |
| `S3_SECRET_KEY` | Секретный ключ S3 | `minioadmin` |
| `S3_SECURE` | Использовать HTTPS | `false` |
| `S3_BUCKET_NAME` | Имя bucket | `task-attachments` |
| `MAX_FILE_SIZE` | Максимальный размер файла в байтах | `10485760` (10MB) |

## Безопасность

- Валидация типов файлов по расширению
- Ограничение размера загружаемых файлов  
- Временные ссылки для скачивания (истекают через 1 час)
- Изоляция файлов по пользователям
- Очистка метаданных при удалении из S3

## Мониторинг  

Сервис предоставляет health check endpoint `/health` для проверки:
- Статуса приложения
- Подключения к MongoDB
- Доступности MinIO (опционально)

## CI/CD

Включен GitLab CI/CD pipeline с этапами:
- **test** - запуск тестов и проверка покрытия
- **build** - сборка и публикация Docker образа  
- **deploy** - развертывание в Kubernetes (когда будет kubeconfig)

## Известные ограничения

1. Максимальный размер файла: 10MB (настраивается)
2. Поддерживаемые форматы: jpg, jpeg, png, gif, pdf, doc, docx, txt
3. Время жизни временных ссылок: 1 час
4. Отсутствует версионирование файлов
5. Нет дедупликации одинаковых файлов

## Roadmap

- [ ] Добавление middleware для авторизации  
- [ ] Поддержка thumbnail для изображений
- [ ] Сжатие изображений при загрузке
- [ ] Batch операции (массовое удаление)
- [ ] Антивирусная проверка файлов
- [ ] Метрики для мониторинга




# file-service



## Getting started

To make it easy for you to get started with GitLab, here's a list of recommended next steps.

Already a pro? Just edit this README.md and make it your own. Want to make it easy? [Use the template at the bottom](#editing-this-readme)!

## Add your files

- [ ] [Create](https://docs.gitlab.com/ee/user/project/repository/web_editor.html#create-a-file) or [upload](https://docs.gitlab.com/ee/user/project/repository/web_editor.html#upload-a-file) files
- [ ] [Add files using the command line](https://docs.gitlab.com/topics/git/add_files/#add-files-to-a-git-repository) or push an existing Git repository with the following command:

```
cd existing_repo
git remote add origin https://gitlab.com/smart-helpdesk/1337ops/file-service.git
git branch -M main
git push -uf origin main
```

## Integrate with your tools

- [ ] [Set up project integrations](https://gitlab.com/smart-helpdesk/1337ops/file-service/-/settings/integrations)

## Collaborate with your team

- [ ] [Invite team members and collaborators](https://docs.gitlab.com/ee/user/project/members/)
- [ ] [Create a new merge request](https://docs.gitlab.com/ee/user/project/merge_requests/creating_merge_requests.html)
- [ ] [Automatically close issues from merge requests](https://docs.gitlab.com/ee/user/project/issues/managing_issues.html#closing-issues-automatically)
- [ ] [Enable merge request approvals](https://docs.gitlab.com/ee/user/project/merge_requests/approvals/)
- [ ] [Set auto-merge](https://docs.gitlab.com/user/project/merge_requests/auto_merge/)

## Test and Deploy

Use the built-in continuous integration in GitLab.

- [ ] [Get started with GitLab CI/CD](https://docs.gitlab.com/ee/ci/quick_start/)
- [ ] [Analyze your code for known vulnerabilities with Static Application Security Testing (SAST)](https://docs.gitlab.com/ee/user/application_security/sast/)
- [ ] [Deploy to Kubernetes, Amazon EC2, or Amazon ECS using Auto Deploy](https://docs.gitlab.com/ee/topics/autodevops/requirements.html)
- [ ] [Use pull-based deployments for improved Kubernetes management](https://docs.gitlab.com/ee/user/clusters/agent/)
- [ ] [Set up protected environments](https://docs.gitlab.com/ee/ci/environments/protected_environments.html)

***

# Editing this README

When you're ready to make this README your own, just edit this file and use the handy template below (or feel free to structure it however you want - this is just a starting point!). Thanks to [makeareadme.com](https://www.makeareadme.com/) for this template.

## Suggestions for a good README

Every project is different, so consider which of these sections apply to yours. The sections used in the template are suggestions for most open source projects. Also keep in mind that while a README can be too long and detailed, too long is better than too short. If you think your README is too long, consider utilizing another form of documentation rather than cutting out information.

## Name
Choose a self-explaining name for your project.

## Description
Let people know what your project can do specifically. Provide context and add a link to any reference visitors might be unfamiliar with. A list of Features or a Background subsection can also be added here. If there are alternatives to your project, this is a good place to list differentiating factors.

## Badges
On some READMEs, you may see small images that convey metadata, such as whether or not all the tests are passing for the project. You can use Shields to add some to your README. Many services also have instructions for adding a badge.

## Visuals
Depending on what you are making, it can be a good idea to include screenshots or even a video (you'll frequently see GIFs rather than actual videos). Tools like ttygif can help, but check out Asciinema for a more sophisticated method.

## Installation
Within a particular ecosystem, there may be a common way of installing things, such as using Yarn, NuGet, or Homebrew. However, consider the possibility that whoever is reading your README is a novice and would like more guidance. Listing specific steps helps remove ambiguity and gets people to using your project as quickly as possible. If it only runs in a specific context like a particular programming language version or operating system or has dependencies that have to be installed manually, also add a Requirements subsection.

## Usage
Use examples liberally, and show the expected output if you can. It's helpful to have inline the smallest example of usage that you can demonstrate, while providing links to more sophisticated examples if they are too long to reasonably include in the README.

## Support
Tell people where they can go to for help. It can be any combination of an issue tracker, a chat room, an email address, etc.

## Roadmap
If you have ideas for releases in the future, it is a good idea to list them in the README.

## Contributing
State if you are open to contributions and what your requirements are for accepting them.

For people who want to make changes to your project, it's helpful to have some documentation on how to get started. Perhaps there is a script that they should run or some environment variables that they need to set. Make these steps explicit. These instructions could also be useful to your future self.

You can also document commands to lint the code or run tests. These steps help to ensure high code quality and reduce the likelihood that the changes inadvertently break something. Having instructions for running tests is especially helpful if it requires external setup, such as starting a Selenium server for testing in a browser.

## Authors and acknowledgment
Show your appreciation to those who have contributed to the project.

## License
For open source projects, say how it is licensed.

## Project status
If you have run out of energy or time for your project, put a note at the top of the README saying that development has slowed down or stopped completely. Someone may choose to fork your project or volunteer to step in as a maintainer or owner, allowing your project to keep going. You can also make an explicit request for maintainers.







-----------------для файл сервиса

Запустите сервис: uvicorn app.main:app --reload
Протестируйте: python -m pytest tests/ -v



-------------------------------------------------------------------------------------------------------------


# На windows:

py -m venv venv
venv\scripts\activate
venv\Scripts\activate


## 🧪 Запуск тестов

```powershell
$env:PYTHONPATH="."; pytest -v





pytest -vvv --tb=long   - Отладочная информация
-----------------


тесты без подключения к базе:
bashpytest tests/integration/test_file_api.py::test_health_check -v




pip install -r requirements.txt

uvicorn app.main:app --reload --host 0.0.0.0 --port 8001

uvicorn app.main:app --reload --host 0.0.0.0 --port 8001 --log-level debug  - лог


pytest --cov=app --cov-report=term-missing  - сделать тесты с покрытием и логированием , скомбинировать


uvicorn main:app --reload  


---------------------

python -m pytest -v  - запуск юнит тестов


------tests

python -m pip install requests pytest
pytest -v   



# Запустить все тесты в файле
pytest tests/integration/test_task_api.py -v

# Запустить конкретный тест
pytest tests/integration/test_task_api.py::TestTaskAPI::test_update_task_success -v

# Запустить все тесты в папке integration
pytest tests/integration/ -v

-------
py -m venv venv
venv\scripts\activate
venv\Scripts\activate



--------------unit-tests


# Запустить только unit-тесты
pytest tests/unit/ -v


# unit-test - с покрытием
pytest tests/unit/ -v --cov=app --cov-report=term-missing

# добавьте флаг --cov-fail-under=80, который провалит сборку, если покрытие будет ниже 80%
pytest tests/unit/ -v --cov=app --cov-report=term-missing --cov-fail-under=80

# Запустить unit-тесты для сервисов
pytest tests/unit/domain/test_services.py -v

# Запустить все тесты
pytest -v --cov=app --cov-report=term-missing


--------------






git add .
git commit -m "fix curl in yml"
git push




deactivate



---------------------




Swagger UI (автодоки): http://127.0.0.1:8000/docs
ReDoc: http://127.0.0.1:8000/redoc



Установи MongoDB локально или используй Docker:
docker run --name mongo-helpdesk -p 27017:27017 -d mongo:7




# удалить процессы

tasklist | findstr uvicorn
taskkill /PID 6784 /F













# Как быстро запустить MinIO локально



docker run -d `
  --name minio `
  -p 9000:9000 `
  -p 9001:9001 `
  -e "MINIO_ROOT_USER=minioadmin" `
  -e "MINIO_ROOT_PASSWORD=minioadmin" `
  -v minio_data:/data `
  minio/minio server /data --console-address ":9001"



🔍 Проверь, что MinIO работает
Открой в браузере:
👉 http://localhost:9001

Логин: minioadmin
Пароль: minioadmin

Если вошёл — MinIO работает.





## 🐳 Запуск зависимостей для тестов

```bash
# MongoDB
docker run -d --name mongodb -p 27017:27017 mongo:latest

# MinIO
docker run -d --name minio -p 9000:9000 -p 9001:9001 -e "MINIO_ROOT_USER=minioadmin" -e "MINIO_ROOT_PASSWORD=minioadmin" minio/minio server /data --console-address ":9001"
















тесты с отладочной информацией:


pytest tests/integration/test_file_api.py::test_upload_file_via_api_success -v -s