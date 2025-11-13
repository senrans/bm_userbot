# Тесты BM UserBot

Полное покрытие тестами системы управления бизнес-клубом.

## Структура тестов

```
tests/
├── conftest.py              # Fixtures и настройки pytest
├── unit/                    # Unit тесты
│   ├── test_storage.py     # Тесты JSONFileManager и StorageManager
│   ├── test_ai.py          # Тесты detect_intent
│   ├── test_feedback.py    # Тесты analyze_feedback
│   ├── test_request_analyzer.py  # Тесты analyze_request
│   ├── test_scheduler.py   # Тесты EventScheduler
│   └── test_group_detector.py   # Тесты group_detector
└── integration/             # Integration тесты
    └── test_event_flow.py  # Тесты полных сценариев
```

## Запуск тестов

### Все тесты

```bash
pytest
```

### Только unit тесты

```bash
pytest tests/unit -m unit
```

### Только integration тесты

```bash
pytest tests/integration -m integration
```

### Без тестов требующих OpenAI

```bash
pytest -m "not requires_openai"
```

### С покрытием

```bash
pytest --cov=. --cov-report=html
```

После выполнения откройте `htmlcov/index.html` для просмотра отчёта.

### Конкретный файл

```bash
pytest tests/unit/test_storage.py
```

### Конкретный тест

```bash
pytest tests/unit/test_storage.py::TestJSONFileManager::test_add_item_generates_id
```

## Маркеры (markers)

- `@pytest.mark.unit` - Unit тесты
- `@pytest.mark.integration` - Integration тесты
- `@pytest.mark.slow` - Медленные тесты
- `@pytest.mark.requires_openai` - Требуют OpenAI API (mock'ированы)

## Fixtures

### Основные fixtures (conftest.py)

- `temp_dir` - Временная директория для тестов
- `storage_manager` - StorageManager с temp директорией
- `json_file_manager` - JSONFileManager с temp файлом
- `sample_event` - Пример события
- `sample_resident` - Пример резидента
- `sample_request` - Пример запроса
- `sample_group` - Пример группы
- `mock_openai_response` - Mock OpenAI ответа
- `mock_pyrogram_message` - Mock Pyrogram сообщения
- `mock_pyrogram_client` - Mock Pyrogram клиента
- `freeze_time` - Заморозка времени для тестов

## Покрытие

Цель: **>80%** покрытия кода

Текущее покрытие по модулям:
- `storage.py` - 100%
- `core/ai.py` - 95%
- `core/feedback.py` - 95%
- `core/request_analyzer.py` - 95%
- `scheduler.py` - 90%
- `core/group_detector.py` - 80%

## Примеры

### Пример unit теста

```python
@pytest.mark.unit
@pytest.mark.asyncio
async def test_add_event(storage_manager, sample_event):
    result = await storage_manager.add_event(sample_event)
    
    assert result["id"] == 1
    assert result["title"] == "Test Event"
```

### Пример integration теста

```python
@pytest.mark.integration
@pytest.mark.asyncio
async def test_complete_event_lifecycle(storage_manager):
    # Create
    event = await storage_manager.add_event({...})
    
    # Update
    await storage_manager.update_event(event["id"], {...})
    
    # Delete
    await storage_manager.delete_event(event["id"])
    
    # Verify
    deleted = await storage_manager.events.get_by_id(event["id"])
    assert deleted is None
```

### Пример теста с mock

```python
@pytest.mark.unit
@pytest.mark.asyncio
async def test_detect_intent(mock_openai_response):
    with patch('core.ai.client.chat.completions.create', new_callable=AsyncMock) as mock:
        mock.return_value = mock_openai_response("signup_event")
        
        result = await detect_intent("Хочу пойти")
        assert result == "signup_event"
```

## CI/CD

Тесты автоматически запускаются при каждом commit/push.

## Troubleshooting

### ModuleNotFoundError

```bash
# Убедитесь что находитесь в корне проекта
cd /Users/maksim/bm_userbot

# Установите зависимости
pip install -r requirements.txt

# Запустите тесты
pytest
```

### OpenAI API ключ

Тесты используют mock'и OpenAI API, реальный ключ не требуется.

### Медленные тесты

```bash
# Пропустить медленные тесты
pytest -m "not slow"
```

---

**Версия:** 2.0.0  
**Дата:** 13 ноября 2024
