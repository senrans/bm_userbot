from abc import ABC, abstractmethod
from typing import Optional
from pathlib import Path
from pyrogram import Client
from storage.json_storage import JSONStorage


class BaseUserBot(ABC):
    def __init__(self, api_id: int, api_hash: str, session_name: str,
                 name: str, storage_path: Path):
        self.api_id = api_id
        self.api_hash = api_hash
        self.session_name = session_name
        self.name = name
        self.storage = JSONStorage(storage_path / f"{name.lower()}_data.json")
        
        self.client = Client(
            session_name,
            api_id=api_id,
            api_hash=api_hash,
            parse_mode="html"
        )
        
        self._setup_handlers()
    
    @abstractmethod
    def _setup_handlers(self):
        pass
    
    async def start(self):
        print(f"[{self.name}] Starting userbot...")
        await self.client.start()
        print(f"[{self.name}] Userbot started successfully")
        await self.client.idle()
    
    async def stop(self):
        print(f"[{self.name}] Stopping userbot...")
        await self.client.stop()
