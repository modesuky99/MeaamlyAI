#!/usr/bin/env python3
"""
Database module for AI Agent - SQLite
Handles users, conversations, messages, and models.
"""

import sqlite3
import hashlib
import json
import time
import os
from pathlib import Path

# Load .env file from project root (one level up)
_env_file = Path(os.path.dirname(os.path.dirname(__file__))) / ".env"
if _env_file.exists():
    with open(_env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ[k.strip()] = v.strip()
from datetime import datetime

DB_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = DB_DIR / "meaamly_ai.db"

# ============================================================
# Schema
# ============================================================
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    name TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    model TEXT DEFAULT 'meaamly',
    created_at REAL NOT NULL,
    last_login REAL,
    is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT DEFAULT 'محادثة جديدة',
    model_key TEXT DEFAULT 'meaamly',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    is_archived INTEGER DEFAULT 0,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    model_key TEXT,
    created_at REAL NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS model_config (
    key TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    icon TEXT DEFAULT '🧠',
    provider TEXT DEFAULT 'OpenCode Zen',
    description TEXT,
    is_free INTEGER DEFAULT 1,
    is_active INTEGER DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_conversations_user ON conversations(user_id);
"""

# ============================================================
# Database Manager
# ============================================================
class Database:
    def __init__(self, db_path=None):
        self.db_path = str(db_path or DB_PATH)
        self.init_db()
        self.seed_defaults()
    
    def get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn
    
    def init_db(self):
        conn = self.get_conn()
        conn.executescript(SCHEMA)
        conn.commit()
        conn.close()
    
    def seed_defaults(self):
        conn = self.get_conn()
        cur = conn.cursor()
        
        # Default models
        models = [
            ('meaamly', 'meaamly AI', '🧠', 'OpenCode Zen', 'الموديل الحصري meaamly AI', 1, 1),
            ('big-pickle', 'Big Pickle', '🥒', 'OpenCode Zen', 'الموديل الأصلي Big Pickle', 1, 1),
            ('deepseek-v4-flash-free', 'DeepSeek V4 Flash', '⚡', 'OpenCode Zen', 'DeepSeek V4 Flash مجاني', 1, 1),
            ('mimo-v2.5-free', 'MiMo V2.5', '🎯', 'OpenCode Zen', 'MiMo-V2.5 Free', 1, 1),
            ('north-mini-code-free', 'North Mini Code', '🌐', 'OpenCode Zen', 'North Mini Code Free', 1, 1),
            ('nemotron-3-ultra-free', 'Nemotron 3 Ultra', '🚀', 'OpenCode Zen', 'Nemotron 3 Ultra Free', 1, 1),
            ('gpt-5-nano', 'GPT 5 Nano', '⭐', 'OpenCode Zen', 'GPT 5 Nano', 0, 1),
            ('claude-3-5-haiku', 'Claude Haiku 3.5', '🍃', 'OpenCode Zen', 'Anthropic Claude Haiku 3.5', 0, 1),
            ('gemini-3-flash', 'Gemini 3 Flash', '💎', 'OpenCode Zen', 'Google Gemini 3 Flash', 0, 1),
        ]
        for m in models:
            cur.execute("""INSERT OR IGNORE INTO model_config (key, name, icon, provider, description, is_free, is_active)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""", m)
        
        # Default users - credentials from env vars or secure defaults
        admin_email = os.environ.get("ADMIN_EMAIL", "mohamed@ai.com")
        admin_pass = os.environ.get("ADMIN_PASSWORD", "admin123")
        admin_name = os.environ.get("ADMIN_NAME", "المدير")
        admin_pwd = hashlib.sha256(admin_pass.encode()).hexdigest()
        user_pwd = hashlib.sha256("user123".encode()).hexdigest()
        now = time.time()
        
        cur.execute("""INSERT OR IGNORE INTO users (email, password, name, role, model, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (admin_email.lower(), admin_pwd, admin_name, "admin", "meaamly", now))
        cur.execute("""INSERT OR IGNORE INTO users (email, password, name, role, model, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    ("admin@ai.com", admin_pwd, "المدير العام", "admin", "meaamly", now))
        cur.execute("""INSERT OR IGNORE INTO users (email, password, name, role, model, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    ("user@ai.com", user_pwd, "مستخدم", "user", "meaamly", now))
        
        conn.commit()
        conn.close()
    
    # ============================================================
    # Users
    # ============================================================
    def authenticate(self, email, password):
        conn = self.get_conn()
        cur = conn.cursor()
        hashed = hashlib.sha256(password.encode()).hexdigest()
        cur.execute("SELECT * FROM users WHERE email=? AND password=? AND is_active=1", (email, hashed))
        user = cur.fetchone()
        if user:
            cur.execute("UPDATE users SET last_login=? WHERE id=?", (time.time(), user['id']))
            conn.commit()
        conn.close()
        return dict(user) if user else None
    
    def get_user_by_email(self, email):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        conn.close()
        return dict(user) if user else None
    
    def get_user_by_id(self, user_id):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id=?", (user_id,))
        user = cur.fetchone()
        conn.close()
        return dict(user) if user else None
    
    def get_all_users(self):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("SELECT id, email, name, role, model, created_at, last_login, is_active FROM users ORDER BY id")
        users = [dict(r) for r in cur.fetchall()]
        conn.close()
        return users
    
    def add_user(self, email, password, name, role="user"):
        conn = self.get_conn()
        cur = conn.cursor()
        hashed = hashlib.sha256(password.encode()).hexdigest()
        try:
            cur.execute("""INSERT INTO users (email, password, name, role, model, created_at)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (email, hashed, name, role, "meaamly", time.time()))
            conn.commit()
            user_id = cur.lastrowid
            conn.close()
            return {"id": user_id, "email": email, "name": name, "role": role}
        except sqlite3.IntegrityError:
            conn.close()
            return None
    
    def delete_user(self, user_id):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("DELETE FROM conversations WHERE user_id=?", (user_id,))
        cur.execute("DELETE FROM users WHERE id=?", (user_id,))
        conn.commit()
        deleted = cur.rowcount > 0
        conn.close()
        return deleted
    
    def update_user_role(self, user_id, role):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
        conn.commit()
        conn.close()
    
    def update_user_model(self, user_id, model_key):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("UPDATE users SET model=? WHERE id=?", (model_key, user_id))
        conn.commit()
        conn.close()
    
    # ============================================================
    # Conversations
    # ============================================================
    def create_conversation(self, user_id, title="محادثة جديدة", model_key="meaamly"):
        conn = self.get_conn()
        cur = conn.cursor()
        now = time.time()
        cur.execute("""INSERT INTO conversations (user_id, title, model_key, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?)""", (user_id, title, model_key, now, now))
        conn.commit()
        conv_id = cur.lastrowid
        conn.close()
        return conv_id
    
    def get_user_conversations(self, user_id, limit=50):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("""SELECT c.*, 
                          (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) as message_count
                       FROM conversations c
                       WHERE c.user_id=? AND c.is_archived=0 
                       ORDER BY c.updated_at DESC LIMIT ?""", (user_id, limit))
        convs = [dict(r) for r in cur.fetchall()]
        conn.close()
        return convs
    
    def get_conversation(self, conv_id):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM conversations WHERE id=?", (conv_id,))
        conv = cur.fetchone()
        conn.close()
        return dict(conv) if conv else None
    
    def update_conversation_title(self, conv_id, title):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("UPDATE conversations SET title=?, updated_at=? WHERE id=?", (title, time.time(), conv_id))
        conn.commit()
        conn.close()
    
    def delete_conversation(self, conv_id):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("DELETE FROM messages WHERE conversation_id=?", (conv_id,))
        cur.execute("DELETE FROM conversations WHERE id=?", (conv_id,))
        conn.commit()
        conn.close()
    
    # ============================================================
    # Messages
    # ============================================================
    def add_message(self, conversation_id, role, content, model_key=None):
        conn = self.get_conn()
        cur = conn.cursor()
        now = time.time()
        cur.execute("""INSERT INTO messages (conversation_id, role, content, model_key, created_at)
                       VALUES (?, ?, ?, ?, ?)""", (conversation_id, role, content, model_key, now))
        msg_id = cur.lastrowid
        cur.execute("UPDATE conversations SET updated_at=? WHERE id=?", (now, conversation_id))
        conn.commit()
        conn.close()
        return msg_id
    
    def get_conversation_messages(self, conv_id):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("""SELECT * FROM messages 
                       WHERE conversation_id=? 
                       ORDER BY id ASC""", (conv_id,))
        msgs = [dict(r) for r in cur.fetchall()]
        conn.close()
        return msgs
    
    def get_or_create_active_conversation(self, user_id, model_key="meaamly"):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("""SELECT id FROM conversations 
                       WHERE user_id=? AND is_archived=0 
                       ORDER BY updated_at DESC LIMIT 1""", (user_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            return row['id']
        return self.create_conversation(user_id, "محادثة جديدة", model_key)
    
    # ============================================================
    # Models config
    # ============================================================
    def get_available_models(self):
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM model_config WHERE is_active=1 ORDER BY is_free DESC, name")
        models = [dict(r) for r in cur.fetchall()]
        conn.close()
        return models

# Global instance
db = Database()
