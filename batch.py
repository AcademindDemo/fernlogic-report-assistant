import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import store
from summary import summarize_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("fernlogic")

for path in map(Path, sys.argv[1:]):
    report = path.read_text()
    message, headers = summarize_report(report, show=lambda text: None, discard=lambda: None)
    store.save_summary(path.stem, "nightly-import", report, message.parsed_output)
    remaining = int(headers["anthropic-ratelimit-input-tokens-remaining"])
    reset = headers["anthropic-ratelimit-input-tokens-reset"]
    needed = message.usage.input_tokens
    log.info("%s saved; input tokens remaining=%d reset=%s, next report needs about %d", path.stem, remaining, reset, needed)
    if remaining < needed:
        wait = (datetime.fromisoformat(reset) - datetime.now(timezone.utc)).total_seconds()
        log.info("waiting %.0f s for the input token limit to refill", wait)
        time.sleep(max(wait, 0))
