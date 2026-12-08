import sys
from pathlib import Path

import store
from summary import client

MAX_SIZE = 500 * 1024 * 1024

path = Path(sys.argv[1])
if path.stat().st_size > MAX_SIZE:
    sys.exit(f"{path.name} is larger than the Files API's 500 MB limit")
if not path.read_bytes().startswith(b"%PDF-"):
    sys.exit(f"{path.name} isn't a PDF")

old_file_id = store.file_id(path.name)
with path.open("rb") as manual:
    uploaded = client.files.upload(file=(path.name, manual, "application/pdf"))
store.save_file_id(path.name, uploaded.id)
print(f"uploaded {path.name} as {uploaded.id}")
if old_file_id:
    print(f"kept the old edition {old_file_id}: delete it with delete_manual.py once nothing references it")
