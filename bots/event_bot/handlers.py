from pyrogram import Client
from pyrogram.types import Message
from pathlib import Path
from core.storage import StorageManager
from core.ai import detect_intent
from core.config import settings
import asyncio


storage = StorageManager(settings.storage_path)


# Simple FSM for Pyrogram (no built-in FSM)
user_states = {}


async def cmd_start(client: Client, message: Message):
    await message.reply_text(
        f"Привет! Я EventBot.\n"
        f"Твой ID: <code>{message.from_user.id}</code>"
    )


async def cmd_help(client: Client, message: Message):
    await message.reply_text(
        "Доступные команды:\n"
        "/start - Начать работу\n"
        "/help - Помощь\n"
        "/info - Информация\n"
        "/send_event - Разослать событие\n"
        "/add_event - Добавить событие\n"
        "/list_events - Список событий\n"
        "/add_resident - Добавить резидента\n"
        "/list_residents - Список резидентов\n"
        "/find_residents - Найти резидентов по компетенции"
    )


async def cmd_info(client: Client, message: Message):
    await message.reply_text("Это EventBot для управления мероприятиями")


async def cmd_add_event(client: Client, message: Message):
    event = await storage.add_event({
        "title": "Новое событие",
        "description": "Описание события",
        "date": "2024-12-31",
        "status": "active",
        "participants": [],
        "user_ids": [message.from_user.id]
    })
    await message.reply_text(f"✅ Событие создано!\nID: {event['id']}\n{event['title']}")


async def cmd_list_events(client: Client, message: Message):
    events = await storage.get_events()
    
    if not events:
        await message.reply_text("Нет активных событий")
        return
    
    text = "📋 <b>Список событий:</b>\n\n"
    for event in events:
        participants_count = len(event.get('participants', []))
        text += (
            f"ID: {event['id']}\n"
            f"📌 {event['title']}\n"
            f"📝 {event.get('description', 'Нет описания')}\n"
            f"📅 {event.get('date', 'Дата не указана')}\n"
            f"👥 Участников: {participants_count}\n"
            f"Статус: {event.get('status', 'unknown')}\n\n"
        )
    
    await message.reply_text(text)


async def cmd_send_event(client: Client, message: Message):
    args = message.text.split(maxsplit=1)
    
    if len(args) < 2:
        await message.reply_text("Использование: /send_event <event_id>")
        return
    
    try:
        event_id = int(args[1])
    except ValueError:
        await message.reply_text("❌ Неверный ID события")
        return
    
    event = await storage.events.get_by_id(event_id)
    
    if not event:
        await message.reply_text(f"❌ Событие с ID {event_id} не найдено")
        return
    
    user_ids = event.get('user_ids', [])
    
    if not user_ids:
        await message.reply_text("❌ Список пользователей пуст")
        return
    
    event_message = (
        f"🎉 <b>{event['title']}</b>\n\n"
        f"📝 {event.get('description', 'Нет описания')}\n"
        f"📅 Дата: {event.get('date', 'Не указана')}\n\n"
        f"Хотите участвовать? Напишите 'Хочу пойти' или 'Записаться'"
    )
    
    success_count = 0
    fail_count = 0
    
    for user_id in user_ids:
        try:
            await client.send_message(
                chat_id=user_id,
                text=event_message
            )
            user_states[user_id] = {"state": "waiting_for_response", "event_id": event_id}
            success_count += 1
            await asyncio.sleep(0.05)
        except Exception as e:
            print(f"Failed to send to {user_id}: {e}")
            fail_count += 1
    
    await message.reply_text(
        f"✅ Рассылка завершена!\n"
        f"Отправлено: {success_count}\n"
        f"Ошибок: {fail_count}"
    )


async def handle_feedback(client: Client, message: Message):
    """Обработка отзыва о мероприятии."""
    user_id = message.from_user.id
    
    if user_id not in user_states:
        return
    
    state_data = user_states[user_id]
    
    if state_data.get('state') != 'waiting_for_feedback':
        return
    
    event_id = state_data.get('event_id')
    
    if not event_id:
        del user_states[user_id]
        return
    
    from core.feedback import analyze_feedback
    from datetime import datetime
    
    analysis = await analyze_feedback(message.text)
    
    event = await storage.events.get_by_id(event_id)
    
    if event:
        feedbacks = event.get('feedbacks', [])
        feedbacks.append({
            "user_id": user_id,
            "text": message.text,
            "sentiment": analysis.get('sentiment'),
            "confidence": analysis.get('confidence'),
            "summary": analysis.get('summary'),
            "received_at": datetime.now().isoformat()
        })
        
        await storage.update_event(event_id, {'feedbacks': feedbacks})
        
        await message.reply_text(
            "✅ Спасибо за ваш отзыв!\n"
            "Мы ценим ваше мнение."
        )
    
    del user_states[user_id]


async def handle_text(client: Client, message: Message):
    user_id = message.from_user.id
    
    if user_id not in user_states:
        return
    
    state_data = user_states[user_id]
    
    if state_data.get('state') == 'waiting_for_response':
        event_id = state_data.get('event_id')
        
        if not event_id:
            del user_states[user_id]
            return
        
        intent = await detect_intent(message.text)
        
        if intent == "signup_event":
            event = await storage.events.get_by_id(event_id)
            
            if not event:
                await message.reply_text("❌ Событие не найдено")
                del user_states[user_id]
                return
            
            participants = event.get('participants', [])
            
            if user_id in participants:
                await message.reply_text("Вы уже записаны на это событие!")
                del user_states[user_id]
                return
            
            participants.append(user_id)
            await storage.update_event(event_id, {'participants': participants})
            
            await message.reply_text(
                f"✅ Отлично! Вы записаны на событие:\n"
                f"🎉 {event['title']}\n"
                f"📅 {event.get('date', 'Дата не указана')}"
            )
        else:
            await message.reply_text(
                "Я понял ваше сообщение, но не смог определить намерение записаться. "
                "Напишите более явно, например: 'Хочу пойти', 'Записаться', 'Я приду'"
            )
        
        del user_states[user_id]


async def cmd_add_resident(client: Client, message: Message):
    """
    Добавить резидента: /add_resident @username Иван Иванов | IT Solutions | разработка,дизайн
    """
    args = message.text.split(maxsplit=1)
    
    if len(args) < 2:
        await message.reply_text(
            "Использование: /add_resident @username Имя | Компания | компетенция1,компетенция2\n"
            "Пример: /add_resident @ivan Иван Иванов | IT Solutions | разработка,дизайн"
        )
        return
    
    try:
        parts = args[1].split('|')
        if len(parts) < 3:
            await message.reply_text("❌ Неверный формат. Используйте: @username Имя | Компания | компетенция1,компетенция2")
            return
        
        username_and_name = parts[0].strip().split(maxsplit=1)
        if len(username_and_name) < 2:
            await message.reply_text("❌ Укажите username и имя")
            return
        
        username = username_and_name[0].replace('@', '')
        name = username_and_name[1]
        company = parts[1].strip()
        competencies = [c.strip() for c in parts[2].split(',')]
        
        try:
            user = await client.get_users(username)
            telegram_id = user.id
        except Exception as e:
            await message.reply_text(f"❌ Не удалось найти пользователя @{username}: {e}")
            return
        
        resident = await storage.add_resident({
            "telegram_id": telegram_id,
            "name": name,
            "company": company,
            "competencies": competencies,
            "contacts": {}
        })
        
        await message.reply_text(
            f"✅ Резидент добавлен!\n\n"
            f"👤 {name}\n"
            f"🏢 {company}\n"
            f"💼 Компетенции: {', '.join(competencies)}\n"
            f"🆔 ID: {resident['id']}"
        )
    
    except Exception as e:
        await message.reply_text(f"❌ Ошибка при добавлении резидента: {e}")


async def cmd_list_residents(client: Client, message: Message):
    """Список всех резидентов."""
    residents = await storage.get_residents()
    
    if not residents:
        await message.reply_text("Нет зарегистрированных резидентов")
        return
    
    text = "👥 <b>Резиденты бизнес-клуба:</b>\n\n"
    
    for resident in residents:
        competencies = resident.get('competencies', [])
        text += (
            f"🔹 {resident.get('name')}\n"
            f"   Компания: {resident.get('company', 'Не указана')}\n"
            f"   Компетенции: {', '.join(competencies) if competencies else 'Не указаны'}\n"
            f"   ID: {resident.get('id')}\n\n"
        )
    
    await message.reply_text(text)


async def cmd_find_residents(client: Client, message: Message):
    """
    Поиск резидентов: /find_residents разработка
    """
    args = message.text.split(maxsplit=1)
    
    if len(args) < 2:
        await message.reply_text("Использование: /find_residents <компетенция>")
        return
    
    competency = args[1]
    residents = await storage.find_residents_by_competency(competency)
    
    if not residents:
        await message.reply_text(f"Резиденты с компетенцией '{competency}' не найдены")
        return
    
    text = f"🔍 Найдено резидентов с компетенцией <b>{competency}</b>:\n\n"
    
    for resident in residents:
        text += (
            f"• {resident.get('name')} - {resident.get('company', 'Не указана')}\n"
            f"  Компетенции: {', '.join(resident.get('competencies', []))}\n\n"
        )
    
    await message.reply_text(text)
