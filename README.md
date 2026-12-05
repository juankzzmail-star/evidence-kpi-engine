# evidence-kpi-engine

Monthly KPIs computed from an organization's own documents. Every number comes with the exact sentence it was taken from, and when no document backs a value, the engine reports that instead of filling the gap.

![KPI report for a fictional organization](docs/report-2026-10.png)

## The problem

Small organizations usually build their monthly reports by hand: someone reads the finance summary, the meeting minutes and the program reports, then copies numbers into a spreadsheet. It takes days, and nobody can tell later where a number came from.

Using an LLM to read the documents speeds this up but adds a new risk: a model that invents a plausible figure, or takes a target for an actual result.

## What it does

- **Reads a month of documents** and splits them into paragraphs, keeping character offsets so every quote can be traced back.
- **Finds the relevant paragraphs** for each KPI with BM25 retrieval.
- **Asks a cascade of LLM providers** (OpenAI, Groq, OpenRouter, any OpenAI-compatible API) for the value, the verbatim quote and the source document. If a provider fails, times out, has no API key or has a retired model, the next one takes over.
- **Checks every answer before accepting it.** The quote must appear in the cited document, and the number must appear in the quote. An answer that fails is rejected and the next provider is asked.
- **Says when it doesn't know.** A KPI with no supporting sentence is reported as `insufficient_evidence` and shown without a value.
- **Watches model retirement dates.** `check-models` warns 30 days before a configured model is retired, and the cascade stops calling it after that date.
- **Runs with no API keys.** An offline rules provider (one regex per KPI) closes the cascade, so the demo and the tests work out of the box.

## How it works

```
documents (YYYY-MM) ─▶ paragraphs + offsets ─▶ BM25 top-k per KPI
                                                    │
                     ┌──────────────────────────────┘
                     ▼
     provider 1 ─▶ provider 2 ─▶ ... ─▶ rules provider
         │ answer: value + quote + doc_id
         ▼
     guard: quote in document? number in quote?
         ├─ yes ─▶ ok, with evidence and character span
         └─ no  ─▶ rejected, try next provider
                   (nobody can back it ─▶ insufficient_evidence)
```

## Run it

```bash
pip install -e ".[dev]"

python -m ekpi report 2026-10 --html docs/report-2026-10.html
python -m ekpi check-models
python -m ekpi serve          # http://127.0.0.1:8000/kpis/2026-10 and /kpis/2026-10/report
pytest
```

To use real LLM providers, set any of `OPENAI_API_KEY`, `GROQ_API_KEY` or `OPENROUTER_API_KEY` (see `.env.example`). Providers and their order live in `config/providers.toml`; KPIs live in `config/kpis.toml`.

With Docker:

```bash
docker build -t evidence-kpi-engine .
docker run -p 8000:8000 evidence-kpi-engine
```

## Tests

31 tests, all offline. Among them:

- a provider that returns a made-up figure with a made-up quote is rejected, and the next provider answers;
- a real quote paired with the wrong number is rejected;
- citing a document that doesn't exist is rejected;
- the revenue target in the finance summary is never reported as actual revenue;
- every accepted value points to the exact characters of its quote in the source file;
- a retired model is skipped without being called.

## Stack

Python 3.11+ · FastAPI · httpx · pytest · Docker. BM25 retrieval is implemented in the project, with no vector database, to keep the demo small.

## Note

This is a clean-room demo of the approach I use in a production system I built for a client: monthly KPIs for 7 areas, calculated from the organization's own documents with RAG and a knowledge graph, a fallback cascade across 9 LLM providers, and tests as a deployment gate. The client's code and data are private. Everything here (the organization, the documents and the numbers) is fictional.

---

Juan Camilo Martínez · AI Automation Engineer · [LinkedIn](https://www.linkedin.com/in/juancamilomartinez) · juan.kzz.mail@gmail.com
