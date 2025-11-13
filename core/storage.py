import json
import aiofiles
from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
from asyncio import Lock
from datetime import datetime


class JSONFileManager:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        
        if not self.file_path.exists():
            self._init_file()
    
    def _init_file(self):
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump([], f, ensure_ascii=False, indent=2)
    
    async def read_all(self) -> List[Dict[str, Any]]:
        async with self._lock:
            async with aiofiles.open(self.file_path, 'r', encoding='utf-8') as f:
                content = await f.read()
                return json.loads(content) if content else []
    
    async def write_all(self, data: List[Dict[str, Any]]) -> None:
        async with self._lock:
            async with aiofiles.open(self.file_path, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(data, ensure_ascii=False, indent=2))
    
    async def add(self, item: Dict[str, Any]) -> Dict[str, Any]:
        data = await self.read_all()
        
        if 'id' not in item:
            max_id = max([entry.get('id', 0) for entry in data], default=0)
            item['id'] = max_id + 1
        
        if 'created_at' not in item:
            item['created_at'] = datetime.now().isoformat()
        
        data.append(item)
        await self.write_all(data)
        return item
    
    async def get_by_id(self, item_id: int) -> Optional[Dict[str, Any]]:
        data = await self.read_all()
        for item in data:
            if item.get('id') == item_id:
                return item
        return None
    
    async def update(self, item_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data = await self.read_all()
        
        for i, item in enumerate(data):
            if item.get('id') == item_id:
                data[i].update(updates)
                data[i]['updated_at'] = datetime.now().isoformat()
                await self.write_all(data)
                return data[i]
        
        return None
    
    async def delete(self, item_id: int) -> bool:
        data = await self.read_all()
        original_length = len(data)
        
        data = [item for item in data if item.get('id') != item_id]
        
        if len(data) < original_length:
            await self.write_all(data)
            return True
        
        return False
    
    async def find(self, condition: Callable[[Dict[str, Any]], bool]) -> List[Dict[str, Any]]:
        data = await self.read_all()
        return [item for item in data if condition(item)]
    
    async def find_one(self, condition: Callable[[Dict[str, Any]], bool]) -> Optional[Dict[str, Any]]:
        data = await self.read_all()
        for item in data:
            if condition(item):
                return item
        return None
    
    async def count(self) -> int:
        data = await self.read_all()
        return len(data)
    
    async def clear(self) -> None:
        await self.write_all([])


class StorageManager:
    def __init__(self, storage_path: Path):
        self.storage_path = storage_path
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        self.events = JSONFileManager(storage_path / "events.json")
        self.requests = JSONFileManager(storage_path / "requests.json")
        self.residents = JSONFileManager(storage_path / "residents.json")
        self.groups = JSONFileManager(storage_path / "groups.json")
    
    async def get_events(self) -> List[Dict[str, Any]]:
        return await self.events.read_all()
    
    async def add_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        return await self.events.add(event)
    
    async def update_event(self, event_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return await self.events.update(event_id, updates)
    
    async def delete_event(self, event_id: int) -> bool:
        return await self.events.delete(event_id)
    
    async def get_requests(self) -> List[Dict[str, Any]]:
        return await self.requests.read_all()
    
    async def add_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        return await self.requests.add(request)
    
    async def update_request(self, request_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return await self.requests.update(request_id, updates)
    
    async def delete_request(self, request_id: int) -> bool:
        return await self.requests.delete(request_id)
    
    async def get_residents(self) -> List[Dict[str, Any]]:
        return await self.residents.read_all()
    
    async def add_resident(self, resident: Dict[str, Any]) -> Dict[str, Any]:
        return await self.residents.add(resident)
    
    async def update_resident(self, resident_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return await self.residents.update(resident_id, updates)
    
    async def delete_resident(self, resident_id: int) -> bool:
        return await self.residents.delete(resident_id)
    
    async def find_resident_by_telegram_id(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        return await self.residents.find_one(lambda r: r.get('telegram_id') == telegram_id)
    
    async def find_active_events(self) -> List[Dict[str, Any]]:
        return await self.events.find(lambda e: e.get('status') == 'active')
    
    async def find_pending_requests(self) -> List[Dict[str, Any]]:
        return await self.requests.find(lambda r: r.get('status') == 'pending')
    
    async def get_groups(self) -> List[Dict[str, Any]]:
        return await self.groups.read_all()
    
    async def add_group(self, group: Dict[str, Any]) -> Dict[str, Any]:
        return await self.groups.add(group)
    
    async def find_group_by_chat_id(self, chat_id: int) -> Optional[Dict[str, Any]]:
        return await self.groups.find_one(lambda g: g.get('telegram_chat_id') == chat_id)
    
    async def find_common_group(self) -> Optional[Dict[str, Any]]:
        return await self.groups.find_one(lambda g: g.get('type') == 'common')
    
    async def find_residents_by_competency(self, competency: str) -> List[Dict[str, Any]]:
        """Поиск резидентов по компетенции."""
        return await self.residents.find(
            lambda r: competency.lower() in [c.lower() for c in r.get('competencies', [])]
        )


if __name__ == "__main__":
    import asyncio
    
    async def example():
        storage = StorageManager(Path("./data"))
        
        print("=== Events Example ===")
        event = await storage.add_event({
            "title": "День рождения",
            "date": "2024-12-31",
            "status": "active"
        })
        print(f"Added event: {event}")
        
        events = await storage.get_events()
        print(f"All events: {events}")
        
        updated = await storage.update_event(event['id'], {"status": "completed"})
        print(f"Updated event: {updated}")
        
        print("\n=== Residents Example ===")
        resident = await storage.add_resident({
            "name": "Иван Иванов",
            "telegram_id": 123456789,
            "apartment": "42"
        })
        print(f"Added resident: {resident}")
        
        found = await storage.find_resident_by_telegram_id(123456789)
        print(f"Found resident by telegram_id: {found}")
        
        print("\n=== Requests Example ===")
        request = await storage.add_request({
            "type": "maintenance",
            "description": "Сломался лифт",
            "status": "pending"
        })
        print(f"Added request: {request}")
        
        pending = await storage.find_pending_requests()
        print(f"Pending requests: {pending}")
    
    asyncio.run(example())
