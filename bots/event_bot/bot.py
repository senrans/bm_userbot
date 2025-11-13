from pathlib import Path
from core.base_bot import BaseUserBot
from pyrogram import filters
from pyrogram.handlers import MessageHandler
from . import handlers


class EventBot(BaseUserBot):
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
            handlers.cmd_info,
            filters.command("info")
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.cmd_add_event,
            filters.command("add_event")
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.cmd_list_events,
            filters.command("list_events")
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.cmd_send_event,
            filters.command("send_event")
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.cmd_add_resident,
            filters.command("add_resident")
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.cmd_list_residents,
            filters.command("list_residents")
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.cmd_find_residents,
            filters.command("find_residents")
        ))
        
        # Text messages (for AI intent detection and feedback)
        self.client.add_handler(MessageHandler(
            handlers.handle_text,
            filters.text & filters.private & ~filters.command(["start", "help", "info", "add_event", "list_events", "send_event", "add_resident", "list_residents", "find_residents"])
        ))
        
        self.client.add_handler(MessageHandler(
            handlers.handle_feedback,
            filters.text & filters.private & ~filters.command(["start", "help", "info", "add_event", "list_events", "send_event", "add_resident", "list_residents", "find_residents"])
        ))
