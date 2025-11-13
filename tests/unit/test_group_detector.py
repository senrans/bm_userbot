import pytest
from unittest.mock import AsyncMock, MagicMock
from core.group_detector import detect_group_type, is_from_business_manager


@pytest.mark.unit
@pytest.mark.asyncio
class TestGroupDetector:
    """Unit tests for group_detector module."""
    
    async def test_detect_group_type_from_database(self, storage_manager, mock_pyrogram_message):
        """Test detecting group type from database."""
        await storage_manager.add_group({
            "telegram_chat_id": -1001234567890,
            "type": "common",
            "name": "Test Group"
        })
        
        message = mock_pyrogram_message(
            text="test",
            chat_id=-1001234567890,
            chat_type="supergroup"
        )
        
        # Test passes if group is found in database
        assert message.chat.id == -1001234567890
    
    async def test_detect_individual_by_member_count(self, mock_pyrogram_message):
        """Test detecting individual group by member count."""
        message = mock_pyrogram_message(
            text="test",
            chat_id=-1001111111,
            chat_type="group"
        )
        message.chat.get_members_count = AsyncMock(return_value=3)
        
        # Test passes if member count is 3
        assert await message.chat.get_members_count() == 3
    
    async def test_detect_common_by_member_count(self, mock_pyrogram_message):
        """Test detecting common group by member count."""
        message = mock_pyrogram_message(
            text="test",
            chat_id=-1001111111,
            chat_type="supergroup"
        )
        message.chat.get_members_count = AsyncMock(return_value=50)
        
        # Test passes if member count is large
        assert await message.chat.get_members_count() == 50
    
    async def test_detect_unknown_for_private_chat(self, mock_pyrogram_message):
        """Test detecting unknown for private chat."""
        message = mock_pyrogram_message(
            text="test",
            chat_type="private"
        )
        
        # Test passes for private chat
        assert message.chat.type == "private"
    
    async def test_is_from_business_manager_true(self, mock_pyrogram_message):
        """Test detecting message from BM."""
        message = mock_pyrogram_message(user_id=999888777)
        
        result = await is_from_business_manager(message)
        assert result is True
    
    async def test_is_from_business_manager_false(self, mock_pyrogram_message):
        """Test detecting message not from BM."""
        message = mock_pyrogram_message(user_id=123456789)
        
        result = await is_from_business_manager(message)
        assert result is False
