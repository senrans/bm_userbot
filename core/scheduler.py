import asyncio
from datetime import datetime, timedelta
from typing import Optional, List
from pathlib import Path
from pyrogram import Client
from core.storage import StorageManager
from core.config import settings


user_states = {}


class EventScheduler:
    def __init__(self, client: Client, storage: StorageManager):
        self.client = client
        self.storage = storage
        self.check_interval = 300
        self.notified_events = {}
        
    def parse_event_datetime(self, event: dict) -> Optional[datetime]:
        """
        Парсит дату и время события из различных форматов.
        Поддерживает: ISO 8601, 'YYYY-MM-DD HH:MM', 'YYYY-MM-DD'
        """
        date_str = event.get('date', '')
        
        if not date_str:
            return None
        
        formats = [
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%d',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        try:
            return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        except (ValueError, AttributeError):
            pass
        
        return None
    
    def get_time_until_event(self, event_datetime: datetime) -> timedelta:
        """Возвращает время до события."""
        now = datetime.now()
        return event_datetime - now
    
    def should_notify(self, event_id: int, notification_type: str) -> bool:
        """
        Проверяет, нужно ли отправлять уведомление.
        Предотвращает повторные уведомления для одного события.
        """
        key = f"{event_id}_{notification_type}"
        
        if key in self.notified_events:
            return False
        
        return True
    
    def mark_as_notified(self, event_id: int, notification_type: str):
        """Помечает событие как уведомлённое."""
        key = f"{event_id}_{notification_type}"
        self.notified_events[key] = datetime.now()
    
    async def request_feedback(self, event: dict):
        """
        Запрашивает отзыв у участников через 1 час после окончания события.
        """
        event_id = event.get('id')
        participants = event.get('participants', [])
        
        if not participants:
            print(f"[Scheduler] Event {event_id}: No participants for feedback")
            return
        
        message = (
            f"🌟 <b>Как вам мероприятие?</b>\n\n"
            f"📌 {event.get('title')}\n\n"
            f"Пожалуйста, поделитесь вашим мнением!"
        )
        
        success_count = 0
        
        for user_id in participants:
            try:
                await self.client.send_message(user_id, message)
                user_states[user_id] = {
                    "state": "waiting_for_feedback",
                    "event_id": event_id
                }
                success_count += 1
                await asyncio.sleep(0.05)
            except Exception as e:
                print(f"[Scheduler] Failed to request feedback from {user_id}: {e}")
        
        print(f"[Scheduler] Event {event_id}: Feedback requested from {success_count} participants")
        self.mark_as_notified(event_id, "feedback")
    
    async def send_notification(self, event: dict, hours_before: int):
        """
        Рассылает уведомления всем участникам события.
        """
        event_id = event.get('id')
        participants = event.get('participants', [])
        
        if not participants:
            print(f"[Scheduler] Event {event_id}: No participants to notify")
            return
        
        if hours_before == 3:
            time_text = "3 часа"
            emoji = "⏰"
        elif hours_before == 1:
            time_text = "1 час"
            emoji = "🔔"
        else:
            time_text = f"{hours_before} час(а)"
            emoji = "⏰"
        
        message = (
            f"{emoji} <b>Напоминание о событии!</b>\n\n"
            f"📌 {event.get('title', 'Событие')}\n"
            f"📝 {event.get('description', 'Нет описания')}\n"
            f"📅 {event.get('date', 'Дата не указана')}\n\n"
            f"⏱ До начала осталось: <b>{time_text}</b>"
        )
        
        success_count = 0
        fail_count = 0
        
        for user_id in participants:
            try:
                await self.client.send_message(
                    chat_id=user_id,
                    text=message
                )
                success_count += 1
                await asyncio.sleep(0.05)
            except Exception as e:
                print(f"[Scheduler] Failed to notify user {user_id}: {e}")
                fail_count += 1
        
        print(
            f"[Scheduler] Event {event_id}: "
            f"Sent {hours_before}h notifications "
            f"(success: {success_count}, failed: {fail_count})"
        )
        
        self.mark_as_notified(event_id, f"{hours_before}h")
    
    async def check_events(self):
        """
        Проверяет все активные события и отправляет уведомления.
        """
        try:
            events = await self.storage.get_events()
            active_events = [e for e in events if e.get('status') == 'active']
            
            if not active_events:
                return
            
            now = datetime.now()
            
            for event in active_events:
                event_id = event.get('id')
                event_datetime = self.parse_event_datetime(event)
                
                if not event_datetime:
                    continue
                
                time_until = self.get_time_until_event(event_datetime)
                
                if time_until.total_seconds() < 0:
                    continue
                
                hours_until = time_until.total_seconds() / 3600
                
                if 2.9 <= hours_until <= 3.1:
                    if self.should_notify(event_id, "3h"):
                        await self.send_notification(event, 3)
                
                elif 0.9 <= hours_until <= 1.1:
                    if self.should_notify(event_id, "1h"):
                        await self.send_notification(event, 1)
                
                elif -1.1 <= hours_until <= -0.9:
                    if self.should_notify(event_id, "feedback"):
                        await self.request_feedback(event)
        
        except Exception as e:
            print(f"[Scheduler] Error in check_events: {e}")
    
    async def start(self):
        """
        Запускает планировщик с периодической проверкой каждые 5 минут.
        """
        print(f"[Scheduler] Started. Checking every {self.check_interval}s (5 min)")
        
        while True:
            try:
                await self.check_events()
                await asyncio.sleep(self.check_interval)
            except asyncio.CancelledError:
                print("[Scheduler] Stopped")
                break
            except Exception as e:
                print(f"[Scheduler] Unexpected error: {e}")
                await asyncio.sleep(self.check_interval)
    
    async def cleanup_old_notifications(self):
        """
        Очищает старые записи об уведомлениях (опционально).
        """
        now = datetime.now()
        to_remove = []
        
        for key, notified_at in self.notified_events.items():
            if now - notified_at > timedelta(days=1):
                to_remove.append(key)
        
        for key in to_remove:
            del self.notified_events[key]
        
        if to_remove:
            print(f"[Scheduler] Cleaned up {len(to_remove)} old notification records")


async def start_scheduler(client: Client, storage_path: Path):
    """
    Вспомогательная функция для запуска планировщика.
    """
    storage = StorageManager(storage_path)
    scheduler = EventScheduler(client, storage)
    await scheduler.start()


if __name__ == "__main__":
    from pyrogram import Client
    
    async def test_scheduler():
        client = Client(
            session_name="test_scheduler",
            api_id=settings.api_id,
            api_hash=settings.api_hash,
            parse_mode="html"
        )
        
        await client.start()
        
        storage = StorageManager(settings.storage_path)
        
        await storage.add_event({
            "title": "Тестовое событие",
            "description": "Проверка scheduler",
            "date": (datetime.now() + timedelta(hours=3, minutes=2)).strftime('%Y-%m-%d %H:%M'),
            "status": "active",
            "participants": [123456789],
        })
        
        scheduler = EventScheduler(client, storage)
        
        print("Running one check cycle...")
        await scheduler.check_events()
        
        await client.stop()
    
    asyncio.run(test_scheduler())
