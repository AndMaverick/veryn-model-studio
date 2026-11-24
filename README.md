# Veryn Model Studio

A local application for creating, comparing and evaluating B2B campaign emails with the specialized Veryn model. It runs on a Mac with Apple silicon, entirely on that computer: no cloud, no account, no API key.

The model is a small open model (Ministral 3B, 4 bit) with a LoRA adapter (V20n) trained for this task. The original delivered package is kept unchanged in [`release_poc/`](release_poc/). Studio wraps it; it does not retrain, replace or edit the adapter.

## Start in two steps (no terminal)
1. Download the source ZIP from the GitHub release and unzip it (no Git needed), or clone the repository.
2. Double-click **Launch Veryn Model Studio.command**. The first time, macOS may ask you to right-click and choose Open.

Studio checks the computer, installs what it needs, downloads and verifies the base model, starts the local service and opens your browser. To stop it, double-click **Stop Veryn Model Studio.command**.

### First launch: measured size and time
{{FIRST_LAUNCH}}

## What is in it
| Home action | What it does |
|---|---|
| Create a campaign | Plain English or a brief form (the real schema), verified sample briefs, a real model run, rendered email with desktop and mobile views, validation result, time, attempts and versions. Edit, regenerate, download, copy, inspect, export. |
| Compare models | Specialized, original untuned, recorded reference outputs, imported outputs and optional configured models. Every output is labeled Live, Recorded or Imported. Blind mode hides identities, shuffles order and records a preference with a reason. |
| Run an evaluation | Quick check, the Original 44 benchmark, or custom briefs imported from JSON, JSONL or CSV. Metrics are computed from the run, never stored. |
| Understand the model | Research results with their conditions and limits, how the model was built, materials import, and the API. |

Everything is also available through a local API for scripts: see [docs/API.md](docs/API.md).

## Results (recorded, from the research)
| 44 unseen briefs, same settings | Original Ministral | Specialized (V20n) |
|---|---|---|
| Valid on first attempt | 1 / 44 | 38 / 44 |
| Valid after up to 3 attempts | 2 / 44 (about 5%) | 43 / 44 (about 98%) |

These were measured during the proof of concept. [docs/TESTING.md](docs/TESTING.md) records what a rerun on a fresh install of this application measured. Comparisons with a frontier model come from earlier model variants under different conditions and are not attributed to V20n; creative quality has not been independently rated for either model. The Understand page and `release_poc/4_Comparative_Assessment.docx` give every comparison with its limits.

## Documentation
- [Guide for everyday use](docs/GUIDE_ZEE.md)
- [Guide for evaluation and comparison](docs/GUIDE_JAMES.md)
- [Technical reference](docs/TECHNICAL_REFERENCE.md), [API](docs/API.md), [troubleshooting](docs/TROUBLESHOOTING.md)
- [What was tested and what was not](docs/TESTING.md)
- [Hosted evaluation note](docs/HOSTED_EVALUATION.md), [five minute demo script](docs/DEMO_SCRIPT.md), [release notes](RELEASE_NOTES.md)
- Original research and delivered package: [`release_poc/`](release_poc/)

## Repository layout
`studio/` engine, server and API. `web/` interface. `launch/` and `scripts/` launcher, preflight, model download and verification, acceptance runner. `data/` research evidence, build story, model manifest. `tests/` automated tests. `release_poc/` the original package, unmodified. `results/` recorded acceptance runs.

## Large files
The 58 MB adapter is committed as a normal file (under GitHub's limit). The base model is never stored here: it is downloaded at first launch from Hugging Face at a pinned revision (`a962dcb09eee4169c890e544c9eb938f1113fdee`) and checked against the hashes in `data/model_manifest.json`.

## Privacy
Studio listens on 127.0.0.1 only. Briefs, outputs and history stay in `~/Veryn Model Studio Data`. No credentials or client campaign data are in this repository. See [NOTICE.md](NOTICE.md) for third party components.
