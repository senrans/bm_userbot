import pytest
import asyncio
from pathlib import Path
import tempfile
import shutil
from datetime import datetime
from typing import Dict, Any
import sys
import importlib.util
import os
from dotenv import load_dotenv

# Load test environment variables BEFORE any imports
test_env_path = Path(__file__).parent.parent / ".env.test"
load_dotenv(test_env_path)

sys.path.insert(0, str(Path(__file__).parent.parent))

# Mock OpenAI AsyncOpenAI to avoid initialization issues
from unittest.mock import MagicMock, AsyncMock
import openai
openai.AsyncOpenAI = MagicMock

# Import storage from core directory
storage_file = Path(__file__).parent.parent / "core" / "storage.py"
spec = importlib.util.spec_from_file_location("storage_module", storage_file)
storage_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(storage_module)

StorageManager = storage_module.StorageManager
JSONFileManager = storage_module.JSONFileManager


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_dir():
    """Create temporary directory for tests."""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path)


@pytest.fixture
async def storage_manager(temp_dir):
    """Create StorageManager instance with temp directory."""
    return StorageManager(temp_dir)


@pytest.fixture
async def json_file_manager(temp_dir):
    """Create JSONFileManager instance with temp file."""
    test_file = temp_dir / "test_data.json"
    return JSONFileManager(test_file)


@pytest.fixture
def sample_event() -> Dict[str, Any]:
    """Sample event data for testing."""
    return {
        "title": "Test Event",
        "description": "This is a test event",
        "date": "2024-12-31 18:00",
        "status": "active",
        "participants": [],
        "user_ids": [123456789, 987654321]
    }


@pytest.fixture
def sample_resident() -> Dict[str, Any]:
    """Sample resident data for testing."""
    return {
        "telegram_id": 123456789,
        "name": "Иван Иванов",
        "company": "IT Solutions",
        "competencies": ["разработка", "дизайн", "маркетинг"],
        "contacts": {}
    }


@pytest.fixture
def sample_request() -> Dict[str, Any]:
    """Sample request data for testing."""
    return {
        "user_id": 123456789,
        "text": "Нужна помощь с полиграфией",
        "category": "полиграфия",
        "tags": ["печать", "дизайн"],
        "competencies": ["дизайн", "полиграфия"],
        "matched_residents": [],
        "status": "active"
    }


@pytest.fixture
def sample_group() -> Dict[str, Any]:
    """Sample group data for testing."""
    return {
        "telegram_chat_id": -1001234567890,
        "type": "common",
        "name": "Общая группа",
        "members": []
    }


@pytest.fixture
def mock_openai_response():
    """Mock OpenAI API response."""
    class MockChoice:
        def __init__(self, content):
            self.message = type('obj', (object,), {'content': content})
    
    class MockResponse:
        def __init__(self, content):
            self.choices = [MockChoice(content)]
    
    return MockResponse


@pytest.fixture
def mock_pyrogram_message():
    """Mock Pyrogram Message object."""
    class MockUser:
        def __init__(self, user_id=123456789):
            self.id = user_id
    
    class MockChat:
        def __init__(self, chat_id=-1001234567890, chat_type="private"):
            self.id = chat_id
            self.type = chat_type
        
        async def get_members_count(self):
            return 3
    
    class MockMessage:
        def __init__(self, text="test", user_id=123456789, chat_id=-1001234567890, chat_type="private"):
            self.text = text
            self.from_user = MockUser(user_id)
            self.chat = MockChat(chat_id, chat_type)
            self._reply_texts = []
        
        async def reply_text(self, text, **kwargs):
            self._reply_texts.append(text)
            return MockMessage(text="reply")
    
    return MockMessage


@pytest.fixture
def mock_pyrogram_client():
    """Mock Pyrogram Client object."""
    class MockClient:
        def __init__(self):
            self._sent_messages = []
        
        async def send_message(self, chat_id, text, **kwargs):
            self._sent_messages.append({
                "chat_id": chat_id,
                "text": text,
                "kwargs": kwargs
            })
            return None
        
        async def get_users(self, username):
            class MockUser:
                id = 123456789
            return MockUser()
    
    return MockClient()


@pytest.fixture
def freeze_time():
    """Fixture to freeze time for testing."""
    from freezegun import freeze_time as _freeze_time
    return _freeze_time
