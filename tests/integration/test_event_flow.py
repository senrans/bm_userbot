import pytest
from unittest.mock import AsyncMock, patch
from datetime import datetime, timedelta


@pytest.mark.integration
@pytest.mark.asyncio
class TestEventFlow:
    """Integration tests for complete event flow."""
    
    async def test_complete_event_lifecycle(self, storage_manager):
        """Test complete lifecycle: create → add participants → update → delete."""
        event = await storage_manager.add_event({
            "title": "Test Event",
            "description": "Integration test",
            "date": "2024-12-31 18:00",
            "status": "active",
            "participants": [],
            "user_ids": [123, 456]
        })
        
        assert event["id"] == 1
        
        await storage_manager.update_event(event["id"], {
            "participants": [123]
        })
        
        updated = await storage_manager.events.get_by_id(event["id"])
        assert 123 in updated["participants"]
        
        await storage_manager.delete_event(event["id"])
        
        deleted = await storage_manager.events.get_by_id(event["id"])
        assert deleted is None
    
    async def test_multiple_events_management(self, storage_manager):
        """Test managing multiple events."""
        event1 = await storage_manager.add_event({
            "title": "Event 1",
            "status": "active",
            "date": "2024-12-20 10:00"
        })
        
        event2 = await storage_manager.add_event({
            "title": "Event 2",
            "status": "active",
            "date": "2024-12-25 15:00"
        })
        
        all_events = await storage_manager.get_events()
        assert len(all_events) == 2
        
        active_events = await storage_manager.find_active_events()
        assert len(active_events) == 2
    
    async def test_event_with_feedback(self, storage_manager):
        """Test event with feedback collection."""
        event = await storage_manager.add_event({
            "title": "Test Event",
            "status": "active",
            "participants": [123, 456],
            "feedbacks": []
        })
        
        feedback_data = {
            "user_id": 123,
            "text": "Great event!",
            "sentiment": "positive",
            "confidence": 0.95,
            "received_at": datetime.now().isoformat()
        }
        
        updated_event = await storage_manager.events.get_by_id(event["id"])
        feedbacks = updated_event.get("feedbacks", [])
        feedbacks.append(feedback_data)
        
        await storage_manager.update_event(event["id"], {"feedbacks": feedbacks})
        
        final_event = await storage_manager.events.get_by_id(event["id"])
        assert len(final_event["feedbacks"]) == 1
        assert final_event["feedbacks"][0]["sentiment"] == "positive"


@pytest.mark.integration
@pytest.mark.asyncio
class TestRequestFlow:
    """Integration tests for request handling flow."""
    
    async def test_complete_request_lifecycle(self, storage_manager):
        """Test complete request lifecycle."""
        await storage_manager.add_resident({
            "telegram_id": 111,
            "name": "Designer",
            "competencies": ["дизайн", "полиграфия"]
        })
        
        await storage_manager.add_resident({
            "telegram_id": 222,
            "name": "Developer",
            "competencies": ["разработка"]
        })
        
        request = await storage_manager.add_request({
            "user_id": 999,
            "text": "Нужна помощь с дизайном",
            "category": "дизайн",
            "competencies": ["дизайн"],
            "matched_residents": [],
            "status": "active"
        })
        
        designers = await storage_manager.find_residents_by_competency("дизайн")
        matched_ids = [r["id"] for r in designers]
        
        await storage_manager.update_request(request["id"], {
            "matched_residents": matched_ids
        })
        
        updated_request = await storage_manager.requests.get_by_id(request["id"])
        assert len(updated_request["matched_residents"]) > 0
    
    async def test_resident_search_by_multiple_competencies(self, storage_manager):
        """Test searching residents by multiple competencies."""
        await storage_manager.add_resident({
            "name": "Multi-skilled",
            "telegram_id": 111,
            "competencies": ["дизайн", "разработка", "маркетинг"]
        })
        
        await storage_manager.add_resident({
            "name": "Designer Only",
            "telegram_id": 222,
            "competencies": ["дизайн"]
        })
        
        designers = await storage_manager.find_residents_by_competency("дизайн")
        assert len(designers) == 2
        
        marketers = await storage_manager.find_residents_by_competency("маркетинг")
        assert len(marketers) == 1
        assert marketers[0]["name"] == "Multi-skilled"
