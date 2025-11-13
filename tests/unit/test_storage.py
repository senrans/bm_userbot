import pytest
from pathlib import Path
from core.storage import JSONFileManager, StorageManager


@pytest.mark.unit
@pytest.mark.asyncio
class TestJSONFileManager:
    """Unit tests for JSONFileManager."""
    
    async def test_init_creates_empty_file(self, temp_dir):
        """Test that initialization creates empty JSON file."""
        test_file = temp_dir / "test.json"
        manager = JSONFileManager(test_file)
        
        assert test_file.exists()
        data = await manager.read_all()
        assert data == []
    
    async def test_add_item_generates_id(self, json_file_manager):
        """Test that add() generates ID automatically."""
        item = {"name": "Test"}
        result = await json_file_manager.add(item)
        
        assert result["id"] == 1
        assert result["name"] == "Test"
        assert "created_at" in result
    
    async def test_add_multiple_items_increments_id(self, json_file_manager):
        """Test that IDs are auto-incremented."""
        item1 = await json_file_manager.add({"name": "First"})
        item2 = await json_file_manager.add({"name": "Second"})
        
        assert item1["id"] == 1
        assert item2["id"] == 2
    
    async def test_get_by_id_returns_item(self, json_file_manager):
        """Test get_by_id returns correct item."""
        await json_file_manager.add({"name": "Test"})
        
        result = await json_file_manager.get_by_id(1)
        assert result is not None
        assert result["name"] == "Test"
    
    async def test_get_by_id_returns_none_if_not_found(self, json_file_manager):
        """Test get_by_id returns None for non-existent ID."""
        result = await json_file_manager.get_by_id(999)
        assert result is None
    
    async def test_update_modifies_item(self, json_file_manager):
        """Test update() modifies existing item."""
        await json_file_manager.add({"name": "Original"})
        
        result = await json_file_manager.update(1, {"name": "Updated"})
        
        assert result is not None
        assert result["name"] == "Updated"
        assert "updated_at" in result
    
    async def test_update_returns_none_if_not_found(self, json_file_manager):
        """Test update() returns None for non-existent ID."""
        result = await json_file_manager.update(999, {"name": "Test"})
        assert result is None
    
    async def test_delete_removes_item(self, json_file_manager):
        """Test delete() removes item."""
        await json_file_manager.add({"name": "Test"})
        
        result = await json_file_manager.delete(1)
        assert result is True
        
        item = await json_file_manager.get_by_id(1)
        assert item is None
    
    async def test_delete_returns_false_if_not_found(self, json_file_manager):
        """Test delete() returns False for non-existent ID."""
        result = await json_file_manager.delete(999)
        assert result is False
    
    async def test_find_returns_matching_items(self, json_file_manager):
        """Test find() returns items matching condition."""
        await json_file_manager.add({"status": "active"})
        await json_file_manager.add({"status": "inactive"})
        await json_file_manager.add({"status": "active"})
        
        results = await json_file_manager.find(lambda x: x.get("status") == "active")
        assert len(results) == 2
    
    async def test_find_one_returns_first_match(self, json_file_manager):
        """Test find_one() returns first matching item."""
        await json_file_manager.add({"name": "First", "status": "active"})
        await json_file_manager.add({"name": "Second", "status": "active"})
        
        result = await json_file_manager.find_one(lambda x: x.get("status") == "active")
        assert result["name"] == "First"
    
    async def test_count_returns_total_items(self, json_file_manager):
        """Test count() returns correct number of items."""
        await json_file_manager.add({"name": "First"})
        await json_file_manager.add({"name": "Second"})
        
        count = await json_file_manager.count()
        assert count == 2
    
    async def test_clear_removes_all_items(self, json_file_manager):
        """Test clear() removes all items."""
        await json_file_manager.add({"name": "First"})
        await json_file_manager.add({"name": "Second"})
        
        await json_file_manager.clear()
        
        data = await json_file_manager.read_all()
        assert data == []


@pytest.mark.unit
@pytest.mark.asyncio
class TestStorageManager:
    """Unit tests for StorageManager."""
    
    async def test_init_creates_all_files(self, temp_dir):
        """Test that initialization creates all JSON files."""
        manager = StorageManager(temp_dir)
        
        assert (temp_dir / "events.json").exists()
        assert (temp_dir / "requests.json").exists()
        assert (temp_dir / "residents.json").exists()
        assert (temp_dir / "groups.json").exists()
    
    async def test_add_event(self, storage_manager, sample_event):
        """Test adding event."""
        result = await storage_manager.add_event(sample_event)
        
        assert result["id"] == 1
        assert result["title"] == "Test Event"
    
    async def test_get_events(self, storage_manager, sample_event):
        """Test getting all events."""
        await storage_manager.add_event(sample_event)
        
        events = await storage_manager.get_events()
        assert len(events) == 1
        assert events[0]["title"] == "Test Event"
    
    async def test_update_event(self, storage_manager, sample_event):
        """Test updating event."""
        event = await storage_manager.add_event(sample_event)
        
        result = await storage_manager.update_event(event["id"], {"status": "completed"})
        
        assert result["status"] == "completed"
    
    async def test_delete_event(self, storage_manager, sample_event):
        """Test deleting event."""
        event = await storage_manager.add_event(sample_event)
        
        result = await storage_manager.delete_event(event["id"])
        assert result is True
        
        events = await storage_manager.get_events()
        assert len(events) == 0
    
    async def test_add_resident(self, storage_manager, sample_resident):
        """Test adding resident."""
        result = await storage_manager.add_resident(sample_resident)
        
        assert result["id"] == 1
        assert result["name"] == "Иван Иванов"
    
    async def test_find_resident_by_telegram_id(self, storage_manager, sample_resident):
        """Test finding resident by telegram_id."""
        await storage_manager.add_resident(sample_resident)
        
        result = await storage_manager.find_resident_by_telegram_id(123456789)
        assert result is not None
        assert result["name"] == "Иван Иванов"
    
    async def test_find_residents_by_competency(self, storage_manager):
        """Test finding residents by competency."""
        await storage_manager.add_resident({
            "telegram_id": 111,
            "name": "Test 1",
            "competencies": ["дизайн", "разработка"]
        })
        await storage_manager.add_resident({
            "telegram_id": 222,
            "name": "Test 2",
            "competencies": ["маркетинг"]
        })
        await storage_manager.add_resident({
            "telegram_id": 333,
            "name": "Test 3",
            "competencies": ["дизайн", "маркетинг"]
        })
        
        results = await storage_manager.find_residents_by_competency("дизайн")
        assert len(results) == 2
    
    async def test_find_common_group(self, storage_manager):
        """Test finding common group."""
        await storage_manager.add_group({
            "telegram_chat_id": -1001111,
            "type": "individual",
            "name": "Individual"
        })
        await storage_manager.add_group({
            "telegram_chat_id": -1002222,
            "type": "common",
            "name": "Common"
        })
        
        result = await storage_manager.find_common_group()
        assert result is not None
        assert result["type"] == "common"
    
    async def test_find_group_by_chat_id(self, storage_manager, sample_group):
        """Test finding group by chat_id."""
        await storage_manager.add_group(sample_group)
        
        result = await storage_manager.find_group_by_chat_id(-1001234567890)
        assert result is not None
        assert result["name"] == "Общая группа"
