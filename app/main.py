# app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .core.database import Database
from .presentation.routers import setup_routes

# Экземпляр приложения будет создан позже, внутри lifespan
# Это необходимо, чтобы избежать циклических импортов в сложных случаях
# Но в данном случае можно и так, если health_check будет использовать app.state.db
# Для простоты, уберем ссылку на core_db в health_check

@asynccontextmanager
async def lifespan(app: FastAPI):
    # === Startup ===
    db = Database()
    await db.connect()
    app.state.db = db  # Сохраняем экземпляр Database в state
    print("✅ Successfully connected to MongoDB")

    yield  # Приложение работает

    # === Shutdown ===
    await db.disconnect()
    print("🔌 MongoDB connection closed")


# Создаём приложение FastAPI с lifespan
app = FastAPI(
    title="File Service API",
    description="API for file management with S3 storage",
    version="1.0.0",
    lifespan=lifespan  # Используем lifespan вместо on_event
)

# Добавляем CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Настраиваем маршруты
setup_routes(app)

@app.get("/")
async def root():
    return {"message": "Welcome to File Service API", "version": "1.0.0"}

# Исправляем health check, чтобы он проверял app.state.db
@app.get("/health")
async def health_check():
    # Проверяем, существует ли подключение в state
    db_instance = getattr(app.state, 'db', None)
    db_status = "connected" if db_instance and db_instance.client else "disconnected"
    return {
        "status": "healthy",
        "service": "file-service",
        "database": db_status
    }
