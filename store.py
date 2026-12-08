import json
import sqlite3

db = sqlite3.connect("fernlogic.db")
db.execute("create table if not exists conversations (conversation_id text primary key, user_id text, messages text)")


def save_conversation(conversation_id, user_id, messages):
    with db:
        db.execute("insert or replace into conversations values (?, ?, ?)", (conversation_id, user_id, json.dumps(messages)))
