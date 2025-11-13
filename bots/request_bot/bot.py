from pathlib import Path
from core.base_bot import BaseUserBot
from pyrogram import filters
from pyrogram.handlers import MessageHandler
from . import handlers


class RequestBot(BaseUserBot):
    def _setup_handlers(self):
        # Commands
        self.client.add_handler(MessageHandler(
            handlers.cmd_start,
            filters.command("start") & filters.private
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.cmd_help,
            filters.command("help")
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.cmd_my_requests,
            filters.command("my_requests")
        ))
        
        # Handle text messages in groups (requests)
        self.client.add_handler(MessageHandler(
            handlers.handle_request,
            filters.text & filters.group & ~filters.command(["start", "help", "my_requests"])
        ))
