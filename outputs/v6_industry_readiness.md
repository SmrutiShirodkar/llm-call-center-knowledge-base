# V6 industry-readiness gap analysis

## Highest-priority changes

1. **Benchmark a stronger structured-output model.** The local 8B model is reliable for JSON shape but still produces semantically weak leaf assignments on ambiguous ASR transcripts. Evaluate candidate models on the same frozen 23-call and full-run slices using extraction success, evidence-quote validity, abstention rate, and agreement across repeated runs. Do not select a model from anecdotal examples.
2. **Make every LLM stage observable and retryable.** Persist request ID, model version, prompt version, stage durations, parse/validation error class, and retry count. Add bounded retries only for transport/JSON-schema failures; never silently fill semantic fields.
3. **Separate extraction confidence from outcome evidence.** `resolved` must remain evidence-backed; unknown is a valid outcome. Use evidence coverage, verifier status, and repeated-run agreement as distinct quality signals rather than a single confidence score.
4. **Preserve ASR and call-context metadata.** Add speaker/channel, call direction, ASR confidence by span, timestamps, and redaction quality. These support error slicing and prevent customer-versus-agent role confusion.
5. **Use reproducible evaluation without manual labels.** Maintain frozen, versioned transcript slices; compare repeated extractions, prompt/model disagreement, schema failure, evidence-quote containment, and abstention patterns. This measures stability, not ground-truth accuracy.

## Software/API requirements before production-like use

- A queue with idempotent `file_id` processing, resumable checkpoints, rate limiting, and dead-letter records.
- Strict JSON-schema/API enforcement plus exponential backoff for retriable errors.
- Versioned prompts, model identifiers, dependency lockfile, input-data hash, and run manifest.
- PII-safe logging: store references or redacted evidence, not unrestricted raw transcript copies.
- Monitor latency percentiles, error rate, validation pass rate, evidence coverage, abstention rate, and shift in issue/action distributions.

## Graph interpretation constraint

The graph is an evidence-backed observational graph. Action-outcome-resolution paths must not be presented as causal effectiveness unless the data contains an appropriate experimental or quasi-experimental design.
