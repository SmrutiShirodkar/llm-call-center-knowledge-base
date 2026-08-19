# V6 full post-run analysis

## Run quality

- **600** calls submitted; **579** extracted successfully (**96.5%**).
- All **21** failures were `OutputParserException` cases caused by an invalid primary/sub-issue pairing. They are model schema-adherence failures, not API, network, or local-runtime failures.
- All successful records passed the post-extraction data contract.
- Leaf verification: **541 verified**, **36 abstained**, **2 not applicable**.

## Resolution evidence

| Resolution state | Successful calls |
|---|---:|
| Unknown | 432 |
| Resolved | 143 |
| Unresolved | 4 |

Unknown resolution maps exactly to the 432 medium-uncertainty records. It is an absence-of-evidence state, not evidence of failure.

## Graph transitions

- **942** issue/action/outcome/resolution path observations.
- **882** observed action events.
- **693** distinct exact transitions; **38** meet the minimum support of three calls.
- High-support paths are dominated by purchase/inventory/lease actions that end with unknown resolution. They identify common observed handling patterns, not successful interventions.
- The clearest repeated resolved pattern is `service-booking :: book-service → book-service → successful → resolved` (4 calls), followed by several purchase and vehicle-information paths with successful action outcomes co-observed with resolution.

## Interpretation boundary

`action outcome → resolution` edges are within-call co-observations. This dataset does not identify counterfactuals, so it cannot support causal claims such as “transfer causes resolution.”

## Priority technical fix

Add a bounded schema-repair retry only for invalid primary/sub-issue pairs: resend the model output with the selected primary issue and its allowed leaf list, request a valid leaf or explicit abstention, and retain the failure record if repair also fails. This directly targets the 21/600 failure class without silently rewriting semantic content.

## Diagram-ready data

- `v6_full_post_run_summary.json`: core run, quality, and graph metrics.
- `v6_full_failure_analysis.csv`: every failed record and failure category.
- `v6_full_supported_exact_transitions.csv`: exact transitions with at least three calls.
- `v6_full_coarse_resolution_pathways.csv`: less granular issue/outcome/resolution co-observations.
