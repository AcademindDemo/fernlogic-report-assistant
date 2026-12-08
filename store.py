import json
import sqlite3

db = sqlite3.connect("fernlogic.db")
db.execute("create table if not exists conversations (conversation_id text primary key, user_id text, messages text)")


def save_summary(report_id, user_id, report, summary):
    messages = [{"role": "user", "content": report}, {"role": "assistant", "content": summary.model_dump_json()}]
    with db:
        db.execute("insert or replace into conversations values (?, ?, ?)", (report_id, user_id, json.dumps(messages)))
