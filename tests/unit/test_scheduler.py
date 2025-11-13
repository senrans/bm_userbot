import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
from freezegun import freeze_time
from core.scheduler import EventScheduler


@pytest.mark.unit
@pytest.mark.asyncio
class TestEventScheduler:
    """Unit tests for EventScheduler."""
    
    @pytest.fixture
    def mock_client(self):
        """Mock Pyrogram client."""
        client = MagicMock()
        client.send_message = AsyncMock()
        return client
    
    @pytest.fixture
    def scheduler(self, mock_client, storage_manager):
        """Create EventScheduler instance."""
        return EventScheduler(mock_client, storage_manager)
    
    def test_parse_event_datetime_iso_format(self, scheduler):
        """Test parsing ISO format datetime."""
        event = {"date": "2024-12-31T18:00:00"}
        result = scheduler.parse_event_datetime(event)
        
        assert result is not None
        assert result.year == 2024
        assert result.month == 12
        assert result.day == 31
        assert result.hour == 18
    
    def test_parse_event_datetime_simple_format(self, scheduler):
        """Test parsing simple format datetime."""
        event = {"date": "2024-12-31 18:00"}
        result = scheduler.parse_event_datetime(event)
        
        assert result is not None
        assert result.hour == 18
        assert result.minute == 0
    
    def test_parse_event_datetime_date_only(self, scheduler):
        """Test parsing date without time."""
        event = {"date": "2024-12-31"}
        result = scheduler.parse_event_datetime(event)
        
        assert result is not None
        assert result.hour == 0
        assert result.minute == 0
    
    def test_parse_event_datetime_invalid(self, scheduler):
        """Test parsing invalid datetime."""
        event = {"date": "invalid"}
        result = scheduler.parse_event_datetime(event)
        
        assert result is None
    
    def test_parse_event_datetime_missing(self, scheduler):
        """Test parsing missing datetime."""
        event = {}
        result = scheduler.parse_event_datetime(event)
        
        assert result is None
    
    def test_should_notify_first_time(self, scheduler):
        """Test should_notify returns True first time."""
        result = scheduler.should_notify(1, "3h")
        assert result is True
    
    def test_should_notify_second_time(self, scheduler):
        """Test should_notify returns False second time."""
        scheduler.mark_as_notified(1, "3h")
        result = scheduler.should_notify(1, "3h")
        assert result is False
    
    def test_should_notify_different_types(self, scheduler):
        """Test should_notify for different notification types."""
        scheduler.mark_as_notified(1, "3h")
        
        result_3h = scheduler.should_notify(1, "3h")
        result_1h = scheduler.should_notify(1, "1h")
        
        assert result_3h is False
        assert result_1h is True
    
    @freeze_time("2024-12-31 16:00:00")
    def test_get_time_until_event(self, scheduler):
        """Test calculating time until event."""
        event_time = datetime(2024, 12, 31, 19, 0, 0)
        result = scheduler.get_time_until_event(event_time)
        
        hours = result.total_seconds() / 3600
        assert 2.9 <= hours <= 3.1
    
    async def test_send_notification_3h(self, scheduler, mock_client, storage_manager):
        """Test sending 3 hour notification."""
        event = await storage_manager.add_event({
            "title": "Test Event",
            "description": "Test",
            "date": "2024-12-31 19:00",
            "participants": [123456789],
            "status": "active"
        })
        
        await scheduler.send_notification(event, 3)
        
        assert mock_client.send_message.called
        call_args = mock_client.send_message.call_args[1]
        assert "3 часа" in call_args["text"]
    
    async def test_send_notification_1h(self, scheduler, mock_client, storage_manager):
        """Test sending 1 hour notification."""
        event = await storage_manager.add_event({
            "title": "Test Event",
            "description": "Test",
            "date": "2024-12-31 19:00",
            "participants": [123456789],
            "status": "active"
        })
        
        await scheduler.send_notification(event, 1)
        
        assert mock_client.send_message.called
        call_args = mock_client.send_message.call_args[1]
        assert "1 час" in call_args["text"]
    
    async def test_send_notification_no_participants(self, scheduler, mock_client, storage_manager):
        """Test that notification is not sent if no participants."""
        event = await storage_manager.add_event({
            "title": "Test Event",
            "participants": [],
            "status": "active"
        })
        
        await scheduler.send_notification(event, 3)
        
        assert not mock_client.send_message.called
    
    async def test_request_feedback(self, scheduler, mock_client, storage_manager):
        """Test requesting feedback."""
        event = await storage_manager.add_event({
            "title": "Test Event",
            "participants": [123456789],
            "status": "active"
        })
        
        await scheduler.request_feedback(event)
        
        assert mock_client.send_message.called
        # send_message called with positional args (user_id, message)
        call_args = mock_client.send_message.call_args[0]
        assert "Как вам мероприятие" in call_args[1]
