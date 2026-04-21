"""Conversation Store - Persistencia de conversaciones usando SQLite."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from sw_agent.core.messages import Message


class ConversationStore:
    """Almacena y recupera conversaciones usando SQLite."""
    
    def __init__(self, storage_dir: Path):
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.storage_dir / "conversations.db"
        self._init_database()
        
    def _init_database(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    thought TEXT,
                    action TEXT,
                    action_input TEXT,
                    observation TEXT,
                    step_number INTEGER,
                    timestamp TEXT NOT NULL,
                    metadata TEXT
                )
            """)
            try:
                conn.execute("CREATE INDEX IF NOT EXISTS idx_conversation_id ON conversations(conversation_id)")
            except sqlite3.OperationalError:
                pass
                
    def save_conversation(self, conversation_id: str, messages: List[Message]) -> None:
        with sqlite3.connect(self.db_path) as conn:
            for msg in messages:
                action_input_json = json.dumps(msg.action_input) if msg.action_input else None
                metadata_json = json.dumps(msg.metadata) if msg.metadata else None
                
                conn.execute("""
                    INSERT INTO conversations (
                        conversation_id, role, content, thought, action,
                        action_input, observation, step_number, timestamp, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    conversation_id, msg.role, msg.content, msg.thought,
                    msg.action, action_input_json, msg.observation,
                    msg.step_number, msg.timestamp.isoformat(), metadata_json
                ))
                
    def load_conversation(self, conversation_id: str) -> List[Message]:
        messages = []
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT role, content, thought, action, action_input,
                       observation, step_number, timestamp, metadata
                FROM conversations
                WHERE conversation_id = ?
                ORDER BY id ASC
            """, (conversation_id,))
            
            for row in cursor.fetchall():
                action_input = json.loads(row[4]) if row[4] else None
                metadata = json.loads(row[8]) if row[8] else {}
                
                msg = Message(
                    role=row[0],
                    content=row[1],
                    thought=row[2],
                    action=row[3],
                    action_input=action_input,
                    observation=row[5],
                    step_number=row[6],
                    timestamp=datetime.fromisoformat(row[7]),
                    metadata=metadata
                )
                messages.append(msg)
        return messages
        
    def list_conversations(self) -> List[Dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT conversation_id, MIN(timestamp) as created,
                       COUNT(*) as message_count
                FROM conversations
                GROUP BY conversation_id
                ORDER BY created DESC
            """)
            return [{"id": row[0], "created": row[1], "message_count": row[2]} for row in cursor.fetchall()]
            
    def delete_conversation(self, conversation_id: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("DELETE FROM conversations WHERE conversation_id = ?", (conversation_id,))
            return cursor.rowcount > 0