# tests/integration/test_file_api.py
import pytest # Импортируем pytest для использования фикстур
from fastapi.testclient import TestClient
from app.main import app # Импортируем приложение

# Убираем глобальное создание client

# ВАЛИДАТОРЫ ДЛЯ API

def _validate_api_upload_response(response):
    """Валидатор ответа API на загрузку файла."""
    assert response.status_code == 201, f"Expected 201, got {response.status_code}"
    data = response.json()
    assert "file_id" in data, "Response missing 'file_id'"
    assert "download_url" in data, "Response missing 'download_url'"
    assert data["size"] > 0, "File size should be greater than 0"
    return True

def _validate_api_error_response(response, expected_status: int, expected_detail: str):
    """Валидатор ошибочных ответов API."""
    assert response.status_code == expected_status
    data = response.json()
    assert "detail" in data
    assert expected_detail in data["detail"]
    return True

# === ТЕСТЫ ===

# Создаем фикстуру для клиента
@pytest.fixture(scope="module") # Или scope="function"
def client():
    # Используем with для правильного запуска lifespan
    with TestClient(app) as c:
        yield c

def test_upload_file_via_api_success(client, sample_file): # Добавляем client и sample_file как фикстуры
    """
    Интеграционный тест: Успешная загрузка файла через API.
    Структура: Arrange → Act → Assert.
    """
    # === Arrange ===
    file_obj, file_data = sample_file("valid_txt")
    files = {"file": (file_obj.name, file_obj, file_data["content_type"])}
    data = {"uploaded_by": "user_123"}

    # === Act ===
    # Используем client из фикстуры
    response = client.post("/files/upload", files=files, data=data)

    # === Assert ===
    assert _validate_api_upload_response(response)

def test_upload_file_via_api_invalid_extension(client, sample_file): # Добавляем client и sample_file как фикстуры
    """
    Интеграционный тест: Загрузка файла с недопустимым расширением.
    Структура: Arrange → Act → Assert.
    """
    # === Arrange ===
    file_obj, file_data = sample_file("invalid_exe")
    files = {"file": (file_obj.name, file_obj, file_data["content_type"])}
    data = {"uploaded_by": "user_123"}

    # === Act ===
    # Используем client из фикстуры
    response = client.post("/files/upload", files=files, data=data)

    # === Assert ===
    assert _validate_api_error_response(response, 400, "File extension")

def test_health_check(client): # Добавляем client как фикстуру
    """
    Интеграционный тест: Проверка health-check эндпоинта.
    """
    # === Act ===
    # Используем client из фикстуры
    response = client.get("/health")

    # === Assert ===
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "file-service"
