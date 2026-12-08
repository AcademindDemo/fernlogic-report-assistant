import json
import sqlite3

db = sqlite3.connect("fernlogic.db")
db.execute("create table if not exists conversations (conversation_id text primary key, user_id text, messages text)")
db.execute("create table if not exists files (name text primary key, file_id text)")


def save_summary(report_id, user_id, report, summary):
    messages = [{"role": "user", "content": report}, {"role": "assistant", "content": summary.model_dump_json()}]
    with db:
        db.execute("insert or replace into conversations values (?, ?, ?)", (report_id, user_id, json.dumps(messages)))


def save_file_id(name, file_id):
    with db:
        db.execute("insert or replace into files values (?, ?)", (name, file_id))


def file_id(name):
    row = db.execute("select file_id from files where name = ?", (name,)).fetchone()
    return row[0] if row else None


def is_referenced(file_id):
    return db.execute("select 1 from files where file_id = ?", (file_id,)).fetchone() is not None
