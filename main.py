import logging
import sys
from pathlib import Path

import anthropic
from pydantic import ValidationError

import store
from summary import summarize_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
log = logging.getLogger("fernlogic")

user_id, path = sys.argv[1], Path(sys.argv[2])
report = path.read_text()


def unavailable(action, error):
    log.error("%s: %s %s request_id=%s", action, error.status_code, error.type, error.request_id)
    sys.exit(f"{path.stem}: Summary unavailable, request {error.request_id}")


def discard():
    print(f"\n{path.stem}: In Progress, partial summary dropped, starting again")


print(f"{path.stem}: In Progress")
try:
    message, _ = summarize_report(report, show=lambda text: print(text, end="", flush=True), discard=discard)
except anthropic.BadRequestError as e:
    unavailable(f"fix the request ({e.api_message})", e)
except anthropic.EnforcedSpendLimitReachedError as e:
    unavailable("raise the spend limit", e)
except anthropic.RateLimitError as e:
    unavailable("slow down", e)
except (anthropic.OverloadedError, anthropic.InternalServerError) as e:
    unavailable("back off", e)
except anthropic.APIStatusError as e:
    unavailable("try again later", e)
except ValidationError:
    sys.exit(f"\n{path.stem}: Summary unavailable, it failed its check")
except anthropic.APIConnectionError:
    log.exception("retry later: no connection to the API")
    sys.exit(f"{path.stem}: Summary unavailable")

summary = message.parsed_output
store.save_summary(path.stem, user_id, report, summary)
print(f"\n{path.stem}: Finished and Saved ({summary.product}, {summary.severity})\n{summary.summary}")
