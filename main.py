import logging
import sys
from pathlib import Path

import store
from summary import summarize_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

user_id, path = sys.argv[1], Path(sys.argv[2])
report = path.read_text()

print(f"{path.stem}: In Progress")
message = summarize_report(report, show=lambda text: print(text, end="", flush=True))
summary = message.parsed_output
store.save_conversation(path.stem, user_id, [{"role": "user", "content": report}, {"role": "assistant", "content": summary.model_dump_json()}])
print(f"\n{path.stem}: Finished and Saved ({summary.product}, {summary.severity})\n{summary.summary}")
