# llm-call-center-knowledge-base

A pipeline that turns raw call center transcripts into structured, evidence-backed data using a locally-run LLM,
then builds a provenance-preserving knowledge graph of issue-action-outcome-resolution pathways on top of it. No
transcript data leaves the machine: extraction runs against a local Ollama model rather than an external API.

## Problem

A call transcript is a wall of unstructured text: hundreds of calls, no consistent way to ask "what was this
call about," "what did the agent actually do," or "was it resolved" without reading every one individually. The
technical question this project explores has two parts: first, whether a small, open-source LLM run entirely
locally can reliably convert that unstructured text into structured, evidence-backed fields; second, whether
those extractions can be safely assembled into a graph of how issues, actions, and resolutions relate to each
other, without overclaiming causality the data doesn't support.

The dataset is a public 92k-call auto-insurance customer service transcript set from HuggingFace (see
References below); this project works with a 600-call subset of it.

## Skills demonstrated

**LLM & GenAI:** LangChain, local LLM inference (Ollama, Llama 3.1 8B), schema-constrained structured output
(Pydantic), prompt engineering across versioned iterations (V3-V6), evidence-grounded extraction (verbatim
quote support per claim), hallucination mitigation via closed-set taxonomy design, two-stage extraction with a
leaf-verification step

**Knowledge Graphs:** LLM-driven entity/relationship extraction, provenance-preserving graph construction
(issue -> action -> outcome -> resolution), explicit causal-vs-correlational edge labeling, minimum-support
transition filtering, graph metrics and path analysis

**Evaluation & MLOps discipline:** versioned experiment tracking with comparable metadata across runs
(extraction success rate, schema validation rate, leaf-assignment coverage), per-call telemetry logging,
resumable long-running batch jobs, controlled-batch-before-full-scale methodology, self-authored
production-readiness gap analysis (observability, retries, PII-safe logging, reproducible evaluation without
manual labels)

**Applied ML/NLP:** unstructured transcript processing, ASR confidence-based quality filtering, embedding/
clustering tooling (scikit-learn, sentence-transformers) for taxonomy refinement, data-driven scope decisions
(withholding a field when the source data couldn't support it)

**Software Engineering:** Python, GUI development (Tkinter), reproducible notebook-driven pipeline design,
modular standalone graph-building library separate from the extraction pipeline

**Privacy & cost-conscious architecture:** on-device inference with zero data egress to third-party APIs,
explicit cost/throughput tradeoff analysis for local vs. hosted model choices

## Approach

The project has two parts: an extraction pipeline (notebook) and an evidence-graph builder (standalone module),
plus a versioned experimental track documenting how the extraction schema evolved.

### 1. Extraction pipeline (`call_center_knowledge_extraction.ipynb`)

1. **Loading and structuring**: reads every transcript JSON, builds a call-level table (one row per call, with
   joined transcript text) and a word-level table (one row per transcribed word, with timestamp and confidence
   score).
2. **Call quality features**: derives non-LLM signals from word-level data, average word confidence, percentage
   of low-confidence words, and silence-gap count, used to filter out transcripts too noisy to extract reliably
   before spending LLM calls on them.
3. **LLM extraction**: an evidence-first Pydantic schema defines the exact structured output the model must
   return, a controlled issue/sub-issue hierarchy, resolution status, explicit agent actions with per-action
   outcomes, and operational events (transfers, callbacks, hold time). Every categorical claim requires a short
   verbatim transcript quote as supporting evidence. A LangChain pipeline against a locally-running Ollama model
   (`llama3.1:8b`) enforces this schema per call; results are validated and saved to `outputs/`.
4. **Visualization**: chart generation is centralized behind a single chart-spec configuration, so the same
   chart definitions render both inside and outside the GUI.
5. **Dashboard**: a Tkinter application assembles the charts, summary KPI cards, filters, and a raw data table
   into one interactive window for exploring the extracted dataset.

### 2. Evidence graph (`evidence_graph.py`)

A standalone module that turns extracted call records into an issue -> action -> outcome -> resolution graph:

- Every node (issue, action, outcome, resolution) and edge carries the transcript evidence quote it was built
  from, so any claim in the graph can be traced back to the specific call and text span that produced it.
- Edges are explicitly labeled with a `causal_interpretation` field (for example `not_causal` for
  outcome-to-resolution co-occurrence), so the graph cannot be misread as claiming an action caused a resolution
  when it was only observed alongside it in the same call.
- Transitions between issue/action/outcome/resolution combinations are aggregated with a minimum-support
  threshold (`min_transition_support`), separating patterns seen often enough to be meaningful from one-off
  noise.
- Calls with no recorded action are still represented in the graph (as `no_recorded_action_to_resolution`
  edges) rather than silently dropped, so the graph's coverage is honest about what was and wasn't extracted.

### 3. Versioned extraction experiments (`outputs/`)

The extraction schema went through several tracked iterations rather than being frozen after one design pass,
each run logged with extraction success rate, schema validation pass rate, and leaf-category assignment
coverage:

- **V4** (`v4_validator_abstention_pilot`): first version with a Pydantic validator enforcing issue/sub-issue
  hierarchy consistency; the model could still abstain from a specific leaf category when the evidence was
  ambiguous.
- **V5** (`v5_prompt_leaf_selection_pilot`): revised prompting to improve how often the model committed to a
  specific leaf category rather than abstaining.
- **V6** (`v6_candidate_constrained_pilot`, `v6_controlled_batch`): a two-stage extraction with a separate
  leaf-verification step, run on progressively larger controlled batches (8 calls, then 23) before scaling up,
  with full experiment metadata (records processed, validation pass rate, verified-leaf coverage, resulting
  graph size) captured in `outputs/v6_experiment_registry.json` for direct comparison across versions.
- A full V6 run across all 600 transcripts is in progress, with per-call telemetry logged to
  `outputs/v6_full_run_telemetry.jsonl` and resumable progress tracked in `outputs/v6_full_run_progress.json`.

`outputs/v6_industry_readiness.md` is a self-authored gap analysis of what this project would need before any
production-like use: a stronger structured-output model benchmarked on frozen evaluation slices, observability
and retries for every LLM call, evaluation methodology that measures extraction stability rather than assuming
ground-truth accuracy, and preserved ASR/call-context metadata for proper error analysis.

## Key design decisions

- **A closed-set schema instead of free-text extraction.** An early version let the LLM assign its own
  issue/topic labels freely, which produced inconsistent categories across similar calls and visible
  hallucination. Constraining every categorical field to a fixed `Literal` set in the Pydantic schema, decided
  empirically after several extraction passes, fixed this. The tradeoff is that the category list has to be
  right before extraction runs at scale, since the model cannot invent a new category mid-run.
- **Evidence quotes as a first-class requirement, not an afterthought.** Every extracted claim (issue, action,
  outcome) requires a short verbatim quote from the transcript as support. This turns "the model said X" into
  "the model said X, and here is the sentence it based that on," which is what makes the resulting graph
  auditable rather than just plausible-looking.
- **Explicitly non-causal graph semantics.** It would be easy to build a graph that implicitly suggests action A
  causes resolution B just by drawing an edge between them. Every edge in this graph is labeled with what kind
  of relationship it actually represents (observed co-occurrence vs. a directly stated outcome), so the graph
  cannot be misread as a causal model without the underlying experimental design to support that claim.
- **Checking what the data can actually support before building a field for it.** Before adding a field like
  call direction or resolution owner, the transcripts were checked for the evidence needed to support it, for
  example, speaker labels are `null` for all 600 transcripts, which is why no `resolution_owner` field was
  built without reliable speaker diarisation to back it (see `notes.md`).
- **A local LLM rather than a hosted API.** Running Ollama locally means no transcript data is sent to a third
  party, and no per-call API cost. The tradeoff is throughput: full transcripts are slow to process locally,
  which is part of why extraction runs are tracked incrementally (controlled batches before a full run) rather
  than assumed to succeed at scale on the first attempt.
- **Quality filtering before extraction, not after.** Using the non-LLM confidence and silence-gap features to
  filter which transcripts get sent to the LLM avoids spending extraction time on transcripts too corrupted to
  produce a trustworthy result in the first place.

## Results

The notebook computes its descriptive summary directly from `outputs/extracted_dataset.csv` on every run,
instead of relying on fixed claims in this README. Extraction runs include a status field, so failed calls are
excluded from descriptive rates and counted separately. These values describe model output; they are not
accuracy or real-world performance metrics until compared against human-labelled transcripts, a limitation
`v6_industry_readiness.md` calls out directly as a prerequisite for any production-like claim.

The V6 controlled batch (23 calls) reached 100% extraction success and schema validation, with verified leaf
category assignment on 20 of 23 calls (2 abstentions, 1 correctly marked not-applicable), producing a 41-node,
95-edge evidence graph with 11 fully observed issue-to-resolution paths. A full 600-call V6 run is in progress.

## Limitations

LLM extraction quality is only as good as the source transcript quality, and call transcriptions are noisy by
nature; even after quality filtering, the extracted dataset has empty fields, occasional malformed values, and
extraction errors. This project does not attempt to quantify extraction accuracy against a human-labeled ground
truth; results are reported as observed, evidence-backed patterns, not as a validated accuracy metric. The
evidence graph represents co-occurrence and stated outcomes, not causal effectiveness, and should not be
interpreted as one without an appropriate experimental design. Scope is intentionally limited to extraction,
graph construction, visualization, and the dashboard; there is no production deployment, no queueing or retry
infrastructure, and no integration with a live call center system, gaps documented explicitly in
`outputs/v6_industry_readiness.md`.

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
exists from a previous run, the extraction step can be skipped and the dashboard section run directly. To build
the evidence graph from an extracted dataset, use `evidence_graph.build_evidence_resolution_graph`.

## Repository structure

```
llm-call-center-knowledge-base/
├── call_center_knowledge_extraction.ipynb   # Extraction pipeline, visualization, dashboard
├── evidence_graph.py                        # Provenance-preserving issue/action/outcome/resolution graph builder
├── notes.md                                 # Working notes: data findings and roadmap
├── requirements.txt
├── data/                                    # 600 source transcript JSON files
└── outputs/
    ├── extracted_dataset.csv                # Latest full extraction (notebook pipeline)
    ├── v4_..., v5_..., v6_...               # Versioned extraction experiment outputs
    ├── v6_experiment_registry.json          # Comparable metadata across all versioned experiments
    ├── v6_evidence_graph_*                  # Graph nodes, edges, paths, transitions, metrics
    ├── v6_full_run_*                        # Progress and telemetry for the full 600-call V6 run
    └── v6_industry_readiness.md             # Self-authored production-readiness gap analysis
```

## References

Dataset source: [92k real-world call center scripts (AIxBlock, HuggingFace)](https://huggingface.co/datasets/AIxBlock/92k-real-world-call-center-scripts-english)


