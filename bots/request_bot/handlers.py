from pyrogram import Client
from pyrogram.types import Message
from core.storage import StorageManager
from core.request_analyzer import analyze_request
from core.config import settings
from datetime import datetime

storage = StorageManager(settings.storage_path)


async def cmd_start(client: Client, message: Message):
    await message.reply_text(
        "👋 Привет! Я RequestBot.\n"
        "Напишите ваш запрос, и я найду подходящих резидентов."
    )


async def cmd_help(client: Client, message: Message):
    await message.reply_text(
        "📖 <b>Как это работает:</b>\n\n"
        "1. Напишите ваш запрос в группе с БМ\n"
        "2. Я проанализирую запрос\n"
        "3. Найду подходящих резидентов\n"
        "4. Опубликую в общей группе\n\n"
        "<b>Команды:</b>\n"
        "/start - Начать\n"
        "/help - Помощь\n"
        "/my_requests - Мои запросы"
    )


async def cmd_my_requests(client: Client, message: Message):
    """Показать запросы пользователя."""
    user_id = message.from_user.id
    
    all_requests = await storage.get_requests()
    user_requests = [r for r in all_requests if r.get('user_id') == user_id]
    
    if not user_requests:
        await message.reply_text("У вас пока нет запросов")
        return
    
    text = "📋 <b>Ваши запросы:</b>\n\n"
    
    for req in user_requests:
        status_emoji = "✅" if req.get('status') == 'closed' else "🔄"
        text += (
            f"{status_emoji} <b>{req.get('category')}</b>\n"
            f"   {req.get('text')[:50]}...\n"
            f"   Дата: {req.get('created_at', '')[:10]}\n\n"
        )
    
    await message.reply_text(text)


async def handle_request(client: Client, message: Message):
    """
    Обработка запроса от резидента.
    Работает только в индивидуальных группах (type=individual).
    """
    if message.chat.type not in ["group", "supergroup"]:
        return
    
    group = await storage.find_group_by_chat_id(message.chat.id)
    
    if not group or group.get('type') != 'individual':
        return
    
    request_text = message.text
    
    await message.reply_text(
        "✅ Ваш запрос принят!\n"
        "Ищу подходящих резидентов для помощи..."
    )
    
    analysis = await analyze_request(request_text)
    
    category = analysis.get('category', 'другое')
    competencies = analysis.get('competencies', [])
    tags = analysis.get('tags', [])
    summary = analysis.get('summary', request_text[:100])
    
    matched_residents = []
    
    for competency in competencies:
        residents = await storage.find_residents_by_competency(competency)
        for resident in residents:
            if resident.get('id') not in matched_residents:
                matched_residents.append(resident.get('id'))
    
    request_data = await storage.add_request({
        "user_id": message.from_user.id,
        "text": request_text,
        "category": category,
        "tags": tags,
        "competencies": competencies,
        "matched_residents": matched_residents,
        "status": "active",
        "group_id": group.get('id')
    })
    
    common_group = await storage.find_common_group()
    
    if not common_group:
        await message.reply_text("❌ Общая группа не настроена")
        return
    
    common_chat_id = common_group.get('telegram_chat_id')
    
    residents_data = await storage.get_residents()
    mentions = []
    
    for resident_id in matched_residents[:5]:
        resident = next((r for r in residents_data if r.get('id') == resident_id), None)
        if resident:
            tg_id = resident.get('telegram_id')
            name = resident.get('name', 'Резидент')
            mentions.append(f"[{name}](tg://user?id={tg_id})")
    
    message_text = (
        f"📢 <b>Новый запрос от резидента</b>\n\n"
        f"📝 Категория: {category}\n"
        f"📄 {summary}\n\n"
    )
    
    if mentions:
        message_text += f"👥 Могут помочь: {', '.join(mentions)}\n\n"
    
    message_text += f"#запрос #{category}"
    
    try:
        await client.send_message(
            chat_id=common_chat_id,
            text=message_text
        )
        
        await message.reply_text(
            "✅ Запрос опубликован в общей группе!\n"
            f"Найдено потенциальных помощников: {len(matched_residents)}"
        )
    
    except Exception as e:
        print(f"Error sending to common group: {e}")
        await message.reply_text("❌ Ошибка при публикации запроса")
