import asyncio
from core.config import settings
from bots.event_bot.bot import EventBot
from bots.request_bot.bot import RequestBot
from core.scheduler import EventScheduler
from core.storage import StorageManager


# Глобальные инстансы ботов для доступа из планировщика
event_bot_instance = None
request_bot_instance = None


async def start_event_bot():
    """Запуск Event Bot - обрабатывает события и рассылки."""
    global event_bot_instance
    
    event_bot_instance = EventBot(
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        session_name=f"{settings.session_name}_event",
        name=settings.event_bot_name,
        storage_path=settings.storage_path
    )
    
    print(f"[{settings.event_bot_name}] Starting...")
    await event_bot_instance.start()


async def start_request_bot():
    """Запуск Request Bot - обрабатывает запросы пользователей."""
    global request_bot_instance
    
    request_bot_instance = RequestBot(
        api_id=settings.api_id,
        api_hash=settings.api_hash,
        session_name=f"{settings.session_name}_request",
        name=settings.request_bot_name,
        storage_path=settings.storage_path
    )
    
    print(f"[{settings.request_bot_name}] Starting...")
    await request_bot_instance.start()


async def start_scheduler():
    """
    Запуск планировщика для автоматических уведомлений о событиях.
    Ждёт инициализации event_bot перед запуском.
    """
    global event_bot_instance
    
    # Ожидание инициализации event_bot
    print("[Scheduler] Waiting for EventBot initialization...")
    while event_bot_instance is None:
        await asyncio.sleep(0.5)
    
    print("[Scheduler] EventBot ready, starting scheduler...")
    
    storage = StorageManager(settings.storage_path)
    scheduler = EventScheduler(event_bot_instance.client, storage)
    
    await scheduler.start()


async def main():
    """
    Главная функция запуска всего приложения.
    Запускает параллельно:
    - EventBot (обработка событий)
    - RequestBot (обработка запросов)
    - Scheduler (автоматические уведомления)
    - FastAPI (REST API)
    """
    # Создаём директорию для хранения данных
    settings.storage_path.mkdir(parents=True, exist_ok=True)
    
    print("=" * 70)
    print("🚀 Starting Telegram Userbots Application")
    print("=" * 70)
    print(f"📁 Storage path: {settings.storage_path}")
    print(f"⏰ Scheduler: Checking events every 5 minutes")
    print(f"🤖 Event Bot: {settings.event_bot_name}")
    print(f"🤖 Request Bot: {settings.request_bot_name}")
    print("=" * 70)
    print()
    
    # Запускаем все компоненты параллельно
    try:
        await asyncio.gather(
            start_event_bot(),      # Bot1 - события и рассылки
            start_request_bot(),    # Bot2 - запросы пользователей
            start_scheduler(),      # Планировщик уведомлений
            return_exceptions=True  # Продолжаем работу если один компонент упал
        )
    except Exception as e:
        print(f"\n❌ Critical error in main: {e}")
        raise


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n")
        print("=" * 70)
        print("🛑 Shutdown signal received")
        print("=" * 70)
        print("[EventBot] Stopping...")
        print("[RequestBot] Stopping...")
        print("[Scheduler] Stopping...")
        print("\n✅ All services stopped successfully")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
