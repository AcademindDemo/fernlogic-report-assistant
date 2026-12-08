import sys

import store
from summary import client

file_id = sys.argv[1]
if store.is_referenced(file_id):
    sys.exit(f"{file_id} is still referenced, so it stays")

client.files.delete(file_id)
print(f"deleted {file_id}")
