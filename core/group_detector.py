from core.storage import StorageManager
from pyrogram.types import Message
from core.config import settings

storage = StorageManager(settings.storage_path)

async def detect_group_type(message: Message) -> str:
    """
    Определяет тип группы: 'common', 'individual' или 'unknown'.
    
    Args:
        message: Сообщение из группы
    
    Returns:
        'common' | 'individual' | 'unknown'
    """
    if message.chat.type not in ["group", "supergroup"]:
        return "unknown"
    
    chat_id = message.chat.id
    
    group = await storage.find_group_by_chat_id(chat_id)
    
    if group:
        return group.get('type', 'unknown')
    
    try:
        members_count = await message.chat.get_members_count()
        
        if members_count <= 3:
            return "individual"
        elif members_count >= 10:
            return "common"
    except:
        pass
    
    return "unknown"


async def is_from_business_manager(message: Message) -> bool:
    """
    Проверяет, от БМ ли сообщение.
    """
    return message.from_user.id == settings.business_manager_id
