import logging
from typing import Literal

import anthropic
from pydantic import BaseModel, ValidationError

import store
from config import SYSTEM, settings

log = logging.getLogger("fernlogic")
client = anthropic.Anthropic(max_retries=settings["max_retries"], timeout=settings["timeout"])

MODEL = settings["model"]
TESTED_FALLBACK_MODEL = settings["tested_fallback_model"]
MANUAL_FILE_ID = store.file_id("fernlogic-manual.pdf")


class Summary(BaseModel):
    product: Literal["Sense S2", "Hub H4", "Pulse"]
    severity: Literal["low", "medium", "high"]
    summary: str


def summarize_report(report, show, discard):
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "document", "source": {"type": "file", "file_id": MANUAL_FILE_ID}},
                {"type": "text", "text": report},
            ],
        }
    ]
    try:
        return stream_summary(MODEL, messages, show)
    except anthropic.OverloadedError as e:
        log.warning("%s overloaded after retries request_id=%s, falling back to %s", MODEL, e.request_id, TESTED_FALLBACK_MODEL)
        return stream_summary(TESTED_FALLBACK_MODEL, messages, show)
    except anthropic.APIStatusError as e:
        if e.type != "overloaded_error":
            raise
        discard()
        log.warning("overloaded_error mid-stream request_id=%s, dropping the partial summary and sending the request again", e.request_id)
        return stream_summary(MODEL, messages, show)


def stream_summary(model, messages, show):
    with client.messages.stream(
        model=model,
        max_tokens=settings["max_tokens"],
        thinking={"type": "disabled"},
        system=SYSTEM,
        messages=messages,
        output_format=Summary,
    ) as stream:
        log.info("summary request_id=%s model=%s prompt=%s", stream.request_id, model, settings["prompt"])
        try:
            for text in stream.text_stream:
                show(text)
        except ValidationError:
            log.error("summary check failed request_id=%s", stream.request_id)
            raise
        return stream.get_final_message(), stream.response.headers
