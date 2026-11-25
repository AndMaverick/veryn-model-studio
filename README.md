# Veryn Model Studio

A local application for creating, comparing and evaluating B2B campaign emails with the specialized Veryn model. It runs on a Mac with Apple silicon, entirely on that computer: no cloud, no account, no API key.

The model is a small open model (Ministral 3B, 4 bit) with a LoRA adapter (V20n) trained for this task. The original delivered package is kept unchanged in [`release_poc/`](release_poc/). Studio wraps it; it does not retrain, replace or edit the adapter.

## Start in two steps (no terminal)
1. Download the source ZIP from the GitHub release and unzip it (no Git needed), or clone the repository.
2. Double-click **Launch Veryn Model Studio.command**. The first time, macOS may ask you to right-click and choose Open.

Studio checks the computer, installs what it needs, downloads and verifies the base model, starts the local service and opens your browser. To stop it, double-click **Stop Veryn Model Studio.command**.

### First launch: measured size and time
Measured on a MacBook Air (Apple silicon, 16 GB, macOS 26.6) installing from the source ZIP with a clean model cache:

| | |
|---|---|
| Download | 2.78 GB base model (one time), plus a 392 MB Python environment |
| First launch, start to ready | **15.6 minutes on a 3 MB/s connection**; 15 min 31 s of it was the model download, so on a faster connection it is mostly the download time. Package installs came from a warm cache on the test Mac and will take longer on a Mac that has never installed them (not measured). |
| Later launches | about **3 seconds** to Studio answering; the model loads in about a second when the first request arrives |
| One email | about **7 seconds** once loaded; **10 seconds** for the first of a session |
| Memory | about 3.1 to 3.4 GB while generating |

Needs: a Mac with Apple silicon (M1 or newer), macOS 13 or later and 8 GB memory or more (these minimums are the launcher's checks; only a 16 GB Mac on macOS 26.6 was tested), about 8 GB free disk for the first launch, and an internet connection for the first launch only. See [docs/TESTING.md](docs/TESTING.md) for exactly what was and was not tested.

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

These were measured during the proof of concept. A rerun of the 44 briefs on a fresh install of this application, on the test Mac, measured the same: 38/44 and 43/44 for the specialized model (all 43 specifications identical to the recorded reference outputs) and 1/44 and 2/44 for the untuned model. Details in [docs/TESTING.md](docs/TESTING.md). Comparisons with a frontier model come from earlier model variants under different conditions and are not attributed to V20n; creative quality has not been independently rated for either model. The Understand page and `release_poc/4_Comparative_Assessment.docx` give every comparison with its limits.

## Documentation
- Handover: [executive quickstart](docs/handover/EXECUTIVE_QUICKSTART.md), [engineering quickstart](docs/handover/ENGINEERING_QUICKSTART.md), [hardware and install](docs/handover/HARDWARE_AND_INSTALL.md), [repository access](docs/handover/REPOSITORY_ACCESS.md)
- [Demonstration video (90 s, real app, real generation)](docs/video/Veryn_Model_Studio_Demo.mp4)
- [Dreamforce 2027 comparison](docs/dreamforce/README.md)
- [Third party licenses](THIRD_PARTY_LICENSES.md)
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

## Screenshots

Captured from the running app on an Apple-silicon Mac (live generation, not mockups).

**Home**

![Home](docs/screenshots/01_home.png)

**Studio brief**

![Studio brief](docs/screenshots/02_studio_brief.png)

**Studio result desktop**

![Studio result desktop](docs/screenshots/03_studio_result_desktop.png)

**Studio result mobile**

![Studio result mobile](docs/screenshots/04_studio_result_mobile.png)

**Studio attempts**

![Studio attempts](docs/screenshots/05_studio_attempts.png)

**Studio spec**

![Studio spec](docs/screenshots/06_studio_spec.png)

**Compare live vs recorded**

![Compare live vs recorded](docs/screenshots/07_compare_live_vs_recorded.png)

**Compare untuned**

![Compare untuned](docs/screenshots/08_compare_untuned.png)

**Blind hidden**

![Blind hidden](docs/screenshots/09_blind_hidden.png)

**Blind revealed**

![Blind revealed](docs/screenshots/10_blind_revealed.png)

**Evaluate home**

![Evaluate home](docs/screenshots/11_evaluate_home.png)

**Evaluate 44 specialized**

![Evaluate 44 specialized](docs/screenshots/12_evaluate_44_specialized.png)

**Evaluate inspect brief**

![Evaluate inspect brief](docs/screenshots/13_evaluate_inspect_brief.png)

**Understand research**

![Understand research](docs/screenshots/14_understand_research.png)

**Understand how built**

![Understand how built](docs/screenshots/15_understand_how_built.png)

**Understand materials**

![Understand materials](docs/screenshots/16_understand_materials.png)

**Understand api**

![Understand api](docs/screenshots/17_understand_api.png)

