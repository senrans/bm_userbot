# 🔧 Техническое руководство BM UserBot

Подробное техническое описание архитектуры, компонентов и внутренних механизмов системы.

---

## 📑 Содержание

1. [Архитектура системы](#архитектура-системы)
2. [Компоненты](#компоненты)
3. [Потоки данных](#потоки-данных)
4. [OpenAI интеграция](#openai-интеграция)
5. [Scheduler механизм](#scheduler-механизм)
6. [FSM (Finite State Machine)](#fsm-finite-state-machine)
7. [Обработка ошибок](#обработка-ошибок)
8. [Производительность](#производительность)

---

## Архитектура системы

### Общая схема

```
┌─────────────────────────────────────────────────────────────────┐
│                         main.py                                 │
│                  (asyncio.gather orchestrator)                  │
└────────────┬────────────┬────────────┬──────────────────────────┘
             │            │            │
             ▼            ▼            ▼
      ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────┐
      │ EventBot │ │RequestBot│ │Scheduler │ │ FastAPI      │
      │(Pyrogram)│ │(Pyrogram)│ │(asyncio) │ │ (Uvicorn)    │
      └────┬─────┘ └────┬─────┘ └────┬─────┘ └──────────────┘
           │            │            │
           └────────────┴────────────┴──────────┐
                                                 ▼
                                        ┌─────────────────┐
                                        │ StorageManager  │
                                        │   (JSON files)  │
                                        └─────────────────┘
                                                 │
                     ┌───────────────────────────┼───────────────────────┐
                     ▼                           ▼                       ▼
              events.json                 requests.json           residents.json
              residents.json              groups.json
```

### Модульная структура

```
core/
├── base_bot.py          → Абстрактный класс BaseUserBot
├── ai.py                → OpenAI detect_intent()
├── feedback.py          → OpenAI analyze_feedback()
├── request_analyzer.py  → OpenAI analyze_request()
└── group_detector.py    → Определение типа группы

bots/
├── event_bot/
│   ├── bot.py          → EventBot класс (наследует BaseUserBot)
│   └── handlers.py     → MessageHandler функции
└── request_bot/
    ├── bot.py          → RequestBot класс
    └── handlers.py     → MessageHandler функции

storage.py              → StorageManager + JSONFileManager
scheduler.py            → EventScheduler класс
main.py                 → Точка входа, orchestration
```

---

## Компоненты

### 1. BaseUserBot (core/base_bot.py)

**Назначение:** Абстрактный базовый класс для всех userbots.

**Ключевые методы:**

```python
class BaseUserBot(ABC):
    def __init__(self, api_id, api_hash, session_name, name, storage_path):
        self.client = Client(session_name, api_id, api_hash)
        self._setup_handlers()  # Абстрактный метод
    
    async def start(self):
        await self.client.start()
        await self.client.idle()
    
    async def stop(self):
        await self.client.stop()
```

**Преимущества:**
- Единообразная инициализация
- Простое наследование для новых ботов
- Изоляция Pyrogram логики

---

### 2. StorageManager (storage.py)

**Назначение:** Управление JSON файлами с thread-safe операциями.

**Архитектура:**

```python
class JSONFileManager:
    """Низкоуровневая работа с одним JSON файлом"""
    
    def __init__(self, file_path):
        self._lock = Lock()  # asyncio.Lock для thread-safety
    
    async def read_all() → List[Dict]
    async def write_all(data: List[Dict])
    async def add(item: Dict) → Dict
    async def get_by_id(id: int) → Optional[Dict]
    async def update(id: int, updates: Dict) → Optional[Dict]
    async def delete(id: int) → bool
    async def find(condition: Callable) → List[Dict]
    async def find_one(condition: Callable) → Optional[Dict]

class StorageManager:
    """Высокоуровневый менеджер всех хранилищ"""
    
    def __init__(self, storage_path):
        self.events = JSONFileManager(storage_path / "events.json")
        self.requests = JSONFileManager(storage_path / "requests.json")
        self.residents = JSONFileManager(storage_path / "residents.json")
        self.groups = JSONFileManager(storage_path / "groups.json")
    
    # Специфичные методы для каждой сущности
    async def find_residents_by_competency(competency: str)
    async def find_common_group()
    async def find_group_by_chat_id(chat_id: int)
```

**Thread-safety механизм:**

```python
async def write_all(self, data: List[Dict]):
    async with self._lock:  # Блокировка на время записи
        async with aiofiles.open(self.file_path, 'w') as f:
            await f.write(json.dumps(data, ensure_ascii=False, indent=2))
```

**Автоматические поля:**
- `id` - автоинкремент (если не указан)
- `created_at` - timestamp создания
- `updated_at` - timestamp обновления

---

### 3. EventScheduler (scheduler.py)

**Назначение:** Периодическая проверка событий и отправка уведомлений.

**Архитектура:**

```python
class EventScheduler:
    def __init__(self, client: Client, storage: StorageManager):
        self.client = client  # Pyrogram клиент EventBot
        self.storage = storage
        self.check_interval = 300  # 5 минут
        self.notified_events = {}  # Кэш отправленных уведомлений
    
    async def start(self):
        """Основной цикл"""
        while True:
            await self.check_events()
            await asyncio.sleep(self.check_interval)
    
    async def check_events(self):
        """Проверка всех активных событий"""
        events = await self.storage.get_events()
        active = [e for e in events if e.get('status') == 'active']
        
        for event in active:
            time_until = self.get_time_until_event(event)
            hours = time_until.total_seconds() / 3600
            
            if 2.9 <= hours <= 3.1:
                await self.send_notification(event, 3)
            elif 0.9 <= hours <= 1.1:
                await self.send_notification(event, 1)
            elif -1.1 <= hours <= -0.9:  # Час после события
                await self.request_feedback(event)
```

**Предотвращение дубликатов:**

```python
def should_notify(self, event_id: int, notification_type: str) -> bool:
    key = f"{event_id}_{notification_type}"
    return key not in self.notified_events

def mark_as_notified(self, event_id: int, notification_type: str):
    key = f"{event_id}_{notification_type}"
    self.notified_events[key] = datetime.now()
```

**Парсинг дат:**

```python
def parse_event_datetime(self, event: dict) -> Optional[datetime]:
    formats = [
        '%Y-%m-%dT%H:%M:%S',    # ISO 8601
        '%Y-%m-%d %H:%M:%S',    # С секундами
        '%Y-%m-%d %H:%M',       # Без секунд
        '%Y-%m-%d',             # Только дата
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(event['date'], fmt)
        except ValueError:
            continue
```

---

### 4. OpenAI Integration

#### detect_intent (core/ai.py)

**Назначение:** Определение намерения пользователя из текста.

**Процесс:**

```python
async def detect_intent(user_message: str) -> str:
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": """
                    Определи намерение из списка:
                    - signup_event: запись на событие
                    - feedback: отзыв
                    - request_help: запрос помощи
                    - other: другое
                    
                    Ответь ТОЛЬКО одним словом.
                """
            },
            {
                "role": "user",
                "content": user_message
            }
        ],
        temperature=0.2,  # Низкая для стабильности
        max_tokens=10
    )
    
    intent = response.choices[0].message.content.strip().lower()
    
    # Проверка валидности
    valid_intents = ["signup_event", "feedback", "request_help", "other"]
    for valid_intent in valid_intents:
        if valid_intent in intent:
            return valid_intent
    
    return "other"  # Безопасное значение по умолчанию
```

**Стоимость:**
- Модель: gpt-4o-mini
- ~10 токенов на запрос
- Цена: ~$0.15 за 1M токенов
- **Один запрос ≈ $0.0000015**

---

#### analyze_feedback (core/feedback.py)

**Назначение:** Sentiment analysis отзывов.

**Процесс:**

```python
async def analyze_feedback(feedback_text: str) -> dict:
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": """
                    Проанализируй отзыв.
                    Верни JSON с ключами:
                    - sentiment: positive/negative/neutral
                    - confidence: 0.0-1.0
                    - summary: краткое описание
                """
            },
            {
                "role": "user",
                "content": feedback_text
            }
        ],
        temperature=0.3,
        response_format={"type": "json_object"}
    )
    
    return json.loads(response.choices[0].message.content)
```

**Возвращаемый формат:**

```json
{
  "sentiment": "positive",
  "confidence": 0.95,
  "summary": "Положительный отзыв о мероприятии"
}
```

---

#### analyze_request (core/request_analyzer.py)

**Назначение:** Анализ запросов резидентов для поиска экспертов.

**Процесс:**

```python
async def analyze_request(request_text: str) -> dict:
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": """
                    Проанализируй запрос резидента.
                    Верни JSON с ключами:
                    - category: основная категория (одно слово)
                    - tags: ключевые слова (массив)
                    - competencies: нужные компетенции (массив)
                    - summary: краткое описание
                """
            },
            {
                "role": "user",
                "content": request_text
            }
        ],
        temperature=0.3,
        response_format={"type": "json_object"}
    )
    
    return json.loads(response.choices[0].message.content)
```

**Пример возврата:**

```json
{
  "category": "полиграфия",
  "tags": ["визитки", "буклеты", "печать"],
  "competencies": ["дизайн", "полиграфия", "печать"],
  "summary": "Нужна помощь с печатью визиток и буклетов"
}
```

---

## Потоки данных

### Поток 1: Рассылка события

```
БМ: /send_event 1
    ↓
EventBot.cmd_send_event()
    ↓
storage.events.get_by_id(1)
    ↓
for user_id in event['user_ids']:
    ↓
    client.send_message(user_id, event_message)
    ↓
    user_states[user_id] = {
        "state": "waiting_for_response",
        "event_id": 1
    }
    ↓
БМ получает: "✅ Рассылка завершена! Отправлено: 15"
```

---

### Поток 2: Регистрация на событие

```
Резидент: "Хочу пойти"
    ↓
EventBot.handle_text()
    ↓
Проверка: user_id in user_states?
    ↓ (да)
state = user_states[user_id]
event_id = state['event_id']
    ↓
intent = await detect_intent("Хочу пойти")
    ↓ (intent == "signup_event")
event = await storage.events.get_by_id(event_id)
    ↓
participants = event['participants']
participants.append(user_id)
    ↓
await storage.update_event(event_id, {'participants': participants})
    ↓
Резидент: "✅ Вы записаны на событие!"
    ↓
del user_states[user_id]
```

---

### Поток 3: Обработка запроса

```
Резидент (в индивидуальной группе): "Нужна помощь с полиграфией"
    ↓
RequestBot.handle_request()
    ↓
Проверка: group.type == "individual"?
    ↓ (да)
RequestBot: "✅ Ваш запрос принят!"
    ↓
analysis = await analyze_request(text)
    ↓
{
  "category": "полиграфия",
  "competencies": ["дизайн", "полиграфия"]
}
    ↓
for competency in competencies:
    residents = await storage.find_residents_by_competency(competency)
    ↓
matched_residents = [2, 5, 8]
    ↓
await storage.add_request({...})
    ↓
common_group = await storage.find_common_group()
    ↓
Формирование сообщения с тегами:
"📢 Новый запрос от резидента..."
    ↓
await client.send_message(common_chat_id, message)
    ↓
RequestBot → Автору: "✅ Запрос опубликован! Найдено: 3"
```

---

### Поток 4: Scheduler уведомления

```
Scheduler цикл (каждые 5 минут)
    ↓
events = await storage.get_events()
    ↓
active_events = filter(status == "active")
    ↓
for event in active_events:
    ↓
    event_datetime = parse_event_datetime(event)
    time_until = event_datetime - now()
    hours_until = time_until.total_seconds() / 3600
    ↓
    if 2.9 <= hours_until <= 3.1:
        ↓
        if should_notify(event_id, "3h"):
            ↓
            for user_id in event['participants']:
                await client.send_message(user_id, notification_3h)
            ↓
            mark_as_notified(event_id, "3h")
    ↓
    if 0.9 <= hours_until <= 1.1:
        (аналогично для 1h)
    ↓
    if -1.1 <= hours_until <= -0.9:
        (запрос отзыва)
```

---

## FSM (Finite State Machine)

### Простая реализация через dict

Поскольку Pyrogram не имеет встроенного FSM, используется простой словарь:

```python
user_states = {}  # {user_id: {"state": "...", "data": {...}}}
```

### Состояния EventBot

**1. waiting_for_response:**
```python
user_states[user_id] = {
    "state": "waiting_for_response",
    "event_id": 1
}
```

Устанавливается: После рассылки события  
Обрабатывается: В `handle_text()` при получении текста  
Завершается: После определения намерения и действия

**2. waiting_for_feedback:**
```python
user_states[user_id] = {
    "state": "waiting_for_feedback",
    "event_id": 1
}
```

Устанавливается: После запроса отзыва  
Обрабатывается: В `handle_feedback()` при получении отзыва  
Завершается: После анализа и сохранения отзыва

### Переходы между состояниями

```
[Начало]
    ↓
/send_event
    ↓
[waiting_for_response]
    ↓
Текстовое сообщение → detect_intent()
    ↓
intent == "signup_event" → Регистрация → [Конец]
intent == "other" → Просьба уточнить → [waiting_for_response]
    ↓
Событие завершилось + 1 час
    ↓
[waiting_for_feedback]
    ↓
Текстовое сообщение → analyze_feedback()
    ↓
Сохранение отзыва → [Конец]
```

---

## Обработка ошибок

### 1. OpenAI API недоступен

```python
try:
    response = await client.chat.completions.create(...)
    result = json.loads(response.choices[0].message.content)
    return result
except Exception as e:
    print(f"Error analyzing request: {e}")
    return {
        "category": "другое",
        "tags": [],
        "competencies": [],
        "summary": request_text[:100]
    }
```

**Стратегия:** Graceful degradation - возвращаем безопасные значения.

---

### 2. Telegram FloodWait

```python
# Pyrogram автоматически обрабатывает FloodWait
# При превышении лимита:
# - Автоматически ждёт указанное время
# - Продолжает выполнение после паузы
# - Логирует предупреждение

# Ручная пауза между сообщениями:
for user_id in user_ids:
    await client.send_message(user_id, message)
    await asyncio.sleep(0.05)  # 50ms задержка
```

**Лимиты:**
- 20 сообщений/сек для userbots
- 30 сообщений/сек для ботов
- Pyrogram соблюдает автоматически

---

### 3. JSON коррупция

```python
async def read_all(self) -> List[Dict[str, Any]]:
    async with self._lock:
        async with aiofiles.open(self.file_path, 'r') as f:
            content = await f.read()
            return json.loads(content) if content else []
```

**Защита:**
- Блокировки (`asyncio.Lock`) предотвращают concurrent writes
- Пустой файл возвращает `[]`
- Invalid JSON вызовет exception (логируется)

**Рекомендация:** Регулярный backup JSON файлов.

---

### 4. Недоступность пользователя

```python
try:
    await client.send_message(user_id, message)
    success_count += 1
except Exception as e:
    print(f"Failed to send to {user_id}: {e}")
    fail_count += 1
    # Продолжаем рассылку
```

**Обработка:**
- Логирование ошибки
- Продолжение рассылки остальным
- Итоговая статистика для БМ

---

## Производительность

### Оптимизации

**1. Асинхронность:**
```python
# Все операции асинхронные
await storage.get_events()
await client.send_message(...)
await detect_intent(...)
```

**2. Параллельный запуск:**
```python
await asyncio.gather(
    start_event_bot(),
    start_request_bot(),
    start_scheduler(),
    start_api()
)
```

**3. Пакетная обработка:**
```python
# Scheduler проверяет все события за один проход
events = await storage.get_events()  # Один запрос
for event in events:
    # Обработка
```

**4. Кэширование уведомлений:**
```python
self.notified_events = {}  # Предотвращает повторные запросы к API
```

---

### Метрики производительности

**Рассылка события (100 пользователей):**
- Время: ~5-7 секунд
- OpenAI вызовов: 0 (только при ответах)
- Telegram API вызовов: 100

**Обработка запроса:**
- Время: ~2-3 секунды
- OpenAI вызовов: 1 (analyze_request)
- Telegram API вызовов: 2 (подтверждение + публикация)
- Storage операций: 3-5 (поиск резидентов, сохранение)

**Scheduler цикл:**
- Частота: каждые 5 минут
- Время: ~1-2 секунды (без уведомлений)
- Время с уведомлениями: +5-10 секунд на 10 участников

---

## Масштабирование

### Текущие ограничения

- **JSON storage:** Подходит до ~10,000 записей
- **Один процесс:** Один сервер
- **Один аккаунт:** Один userbot

### Пути масштабирования

**1. Миграция на PostgreSQL:**
```python
class DatabaseStorage:
    async def get_events(self):
        return await db.fetch("SELECT * FROM events WHERE status = 'active'")
```

**2. Redis для FSM:**
```python
# Вместо in-memory dict
await redis.set(f"user_state:{user_id}", json.dumps(state))
```

**3. Горизонтальное масштабирование:**
- Несколько инстансов RequestBot (разные аккаунты)
- Load balancer перед FastAPI
- Общая база данных

**4. Message Queue:**
```python
# RabbitMQ/Kafka для обработки запросов
await queue.publish("request_received", request_data)
```

---

## Безопасность

### Текущие меры

**1. Файлы сессий защищены:**
```gitignore
*.session
*.session-journal
.env
```

**2. Environment variables:**
```python
settings = Settings(_env_file=".env")  # Никогда не в коде
```

**3. Rate limiting:**
```python
await asyncio.sleep(0.05)  # Между сообщениями
```

**4. Input validation:**
```python
try:
    event_id = int(args[1])
except ValueError:
    await message.reply_text("❌ Неверный ID")
```

---

### Рекомендации

1. **Регулярный backup JSON файлов**
2. **Мониторинг логов на ошибки**
3. **Ротация OpenAI API ключей**
4. **2FA для Telegram аккаунта БМ**
5. **Firewall для FastAPI порта**

---

## Заключение

Эта техническая документация описывает внутренние механизмы BM UserBot системы. Для других аспектов см.:

- [SCENARIOS.md](SCENARIOS.md) - Сценарии использования
- [MVP_FINAL_REPORT.md](MVP_FINAL_REPORT.md) - Полный отчёт о реализации
- [README.md](../README.md) - Общая документация

**Версия:** 2.0.0  
**Дата:** 13 ноября 2024
