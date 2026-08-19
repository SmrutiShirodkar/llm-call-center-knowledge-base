Run a small V5 LLM pilot and inspect outputs.
Add uncertainty and reliability analysis.
Run embedding clustering/topic discovery; refine the issue taxonomy.
Re-run V5 at scale with the refined taxonomy.
Build the evidence-backed issue → action → outcome → resolution graph.
Analyse graph transitions and resolution pathways.
Add retrieval of similar previously resolved calls.

Call-direction / requester-evidence findings:
- The transcripts appear predominantly inbound: 477 of 600 (79.5%) begin with an inbound-style greeting such as “thank you for calling” or “how may I help”.
- Speaker labels are unavailable: all 600 transcripts have `speaker: null` at word level.
- At least 5 calls contain callback or voicemail cues, so outbound/follow-up interactions exist.
- Do not assume every call expresses a “customer purpose”. Use the requesting party’s stated purpose or desired outcome instead.
- Future evidence-backed fields: `call_direction` (`inbound`, `outbound`, or `unknown`, only with an opening-phrase cue) and `requested_outcome` with `requester_evidence`.
- Do not add an inferred `resolution_owner` field without reliable speaker diarisation.
