# llm-call-center-knowledge-base

A pipeline that turns 600 raw call center transcripts into structured, queryable data using a locally-run LLM,
with a Tkinter dashboard for exploring the results. No transcript data leaves the machine: extraction runs
against a local Ollama model rather than an external API.

## Problem

A call transcript is a wall of unstructured text: hundreds of calls, no consistent way to ask "what was this
call about" or "was it resolved" without reading every one individually. The technical question this project
explores is whether a small, open-source LLM run entirely locally can reliably convert that unstructured text
into structured fields, issue category, sub-issue, actions taken, resolution outcome, customer sentiment,
accurately enough to be useful, and whether that structured output can support real analysis and visualization
on top of it.

The dataset is a public 92k-call auto-insurance customer service transcript set from HuggingFace (see
References below); this project works with a 600-call subset of it.

## Approach

The pipeline runs in five stages, implemented in `call_center_knowledge_extraction.ipynb`:

1. **Loading and structuring**: reads every transcript JSON, builds a call-level table (one row per call, with
   joined transcript text) and a word-level table (one row per transcribed word, with timestamp and confidence
   score).
2. **Call quality features**: derives non-LLM signals from word-level data, average word confidence, percentage
   of low-confidence words, and silence-gap count, used to filter out transcripts too noisy to extract
   reliably before spending LLM calls on them.
3. **LLM extraction**: a Pydantic schema defines the exact structured output the model must return (primary
   issue, sub-issue, actions taken, resolution outcome, customer sentiment, all as closed-set categorical
   fields, not free text). A LangChain pipeline against a locally-running Ollama model (`llama3.1:8b`) enforces
   this schema per call, and results are cleaned (duplicate removal, missing-value handling) and saved to
   `outputs/`.
4. **Visualization**: chart generation is centralized behind a single chart-spec configuration, so the same
   chart definitions render both inside and outside the GUI.
5. **Dashboard**: a Tkinter application assembles the charts, summary KPI cards, filters, and a raw data table
   into one interactive window for exploring the extracted dataset.

## Key design decisions

- **A closed-set schema instead of free-text extraction.** An early version let the LLM assign its own
  issue/topic labels freely, which produced inconsistent categories across similar calls and visible
  hallucination. Constraining every categorical field to a fixed `Literal` set in the Pydantic schema, decided
  empirically after several extraction passes, fixed this. The tradeoff is that the category list has to be
  right before extraction runs at scale, since the model cannot invent a new category mid-run.
- **A local LLM rather than a hosted API.** Running Ollama locally means no transcript data is sent to a third
  party, and no per-call API cost. The tradeoff is throughput: full transcripts are slow to process locally
  (roughly 35 seconds per call in small batches), which is part of why this project's scope stays at 600 calls
  rather than the full 92k-call source dataset.
- **Quality filtering before extraction, not after.** Using the non-LLM confidence and silence-gap features to
  filter which transcripts get sent to the LLM avoids spending extraction time on transcripts too corrupted to
  produce a trustworthy result in the first place.

## Results

Across the 600 processed calls: a 56.2% resolution rate, with a low observed probability of a repeat call
following an unresolved one. Customer sentiment skewed mostly neutral to positive. Churn-to-complaint risk was
present but low. The extracted data showed no detectable gap between the knowledge source referenced during a
call and the resolution steps taken, though that specific signal is one that likely needs validation against a
human reviewer rather than being taken as fully reliable from LLM extraction alone.

## Limitations

LLM extraction quality is only as good as the source transcript quality, and call transcriptions are noisy by
nature; even after quality filtering, the extracted dataset has empty fields, occasional malformed values, and
extraction errors. This project does not attempt to quantify extraction accuracy against a human-labeled ground
truth, results are reported as observed patterns in the extracted data, not as a validated accuracy metric.
Scope is intentionally limited to extraction, visualization, and the dashboard; there is no real-time pipeline,
no production deployment, and no integration with a live call center system.

## Running it

Requires Python 3.10+ and a local Ollama installation:

```bash
pip install -r requirements.txt
brew install ollama          # or see https://ollama.com for other platforms
ollama serve                 # in one terminal
ollama run llama3.1:8b       # in another, to pull and start the model
```

Place transcript JSON files in `data/` (600 sample transcripts are included in this repo), then open
`call_center_knowledge_extraction.ipynb` and run cells in order. If `outputs/extracted_dataset.csv` already
exists from a previous run, the extraction step can be skipped and the dashboard section run directly.

## References

Dataset source: [92k real-world call center scripts (AIxBlock, HuggingFace)](https://huggingface.co/datasets/AIxBlock/92k-real-world-call-center-scripts-english)
