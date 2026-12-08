# Fernlogic report assistant

A small Python backend that summarizes a customer's weekly Pulse analytics report against Fernlogic's product manual (`fernlogic-manual.pdf`) with Claude, streaming the summary while it's written and saving it once it's finished.

This is a demo for Academind's Claude Certified Developer course; the concepts are the same in any language Anthropic's SDKs serve. Fernlogic, its customers and their reports are made up.

## Run it

You need [uv](https://docs.astral.sh/uv/) and your own Anthropic API key.

```sh
export ANTHROPIC_API_KEY=your-key
export FERNLOGIC_ENV=dev
uv run upload_manual.py fernlogic-manual.pdf
uv run main.py u_1042 reports/report-4182.txt
```

`upload_manual.py` uploads the manual once through the Files API and stores its file id; every summary references that id. Run it again only for a new edition of the manual: it stores the new id and keeps the old file, since a running backend still references the old id until it restarts. Once nothing references it, `uv run delete_manual.py <old file id>` deletes it; it refuses while the store still holds that id.

The nightly import summarizes several reports in a row and paces itself on the API's rate-limit headers:

```sh
uv run batch.py reports/report-4182.txt reports/report-4190.txt reports/report-4201.txt
```

`FERNLOGIC_ENV` picks the settings in `config/` (`dev`, `staging` or `production`): model, tested fallback model, `max_tokens`, timeout, retries and the prompt version in `prompts/`. The key only ever comes from the environment.

## The fault proxy

`fault_proxy.py` passes every request to `api.anthropic.com` unchanged and fails the ones you ask it to, in order:

- `529`: answers with the API's `overloaded_error`
- `429`: answers with the API's `rate_limit_error` and `retry-after: 3`
- `cut`: sends the real stream, then ends it with an `overloaded_error` event
- `pass`: forwards the request

Every failure the proxy makes is marked `INJECTED` in its log; everything else is the API's real answer. It saves each request and response in `proxy-log/`.

```sh
uv run fault_proxy.py 529 529 529 cut
ANTHROPIC_BASE_URL=http://localhost:8787 uv run main.py u_1042 reports/report-4182.txt
```

## Steps

Each tag is a working state of the project:

- `step-0-before`: a naive retry loop around the streaming call
- `step-1-errors`: read the error class, let the SDK retry with backoff
- `step-2-limits`: pace on rate-limit headers, fall back to a tested model
- `step-3-stream`: a summary is finished only after `message_stop`
- `step-4-files`: upload the manual once, send its file id
- `step-5-config`: settings per environment (also tagged `build-report-assistant`)
