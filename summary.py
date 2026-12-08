import base64
import time
from pathlib import Path
from typing import Literal

import anthropic
from pydantic import BaseModel

client = anthropic.Anthropic()

MANUAL = base64.standard_b64encode(Path("fernlogic-manual.pdf").read_bytes()).decode()
SYSTEM = "Summarize the customer report. Cite the pages of fernlogic-manual.pdf that support each point."


class Summary(BaseModel):
    product: Literal["Sense S2", "Hub H4", "Pulse"]
    severity: Literal["low", "medium", "high"]
    summary: str


def summarize_report(report, show):
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": MANUAL}},
                {"type": "text", "text": report},
            ],
        }
    ]
    for attempt in range(3):
        try:
            with client.messages.stream(
                model="claude-haiku-5-5",
                max_tokens=1024,
                thinking={"type": "disabled"},
                system=SYSTEM,
                messages=messages,
                output_format=Summary,
            ) as stream:
                for text in stream.text_stream:
                    show(text)
                return stream.get_final_message()
        except Exception:
            time.sleep(1)
