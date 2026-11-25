# What was tested, and what was not

Everything below was run for this release. Raw records are in `results/` (acceptance runs, the fresh install log). Where something was not run, it says **unverified**; nothing here is assumed.

**Test machine for the real model tests:** MacBook Air, Apple silicon, 16 GB memory, macOS 26.6, Python 3.11.18 (installed by the launcher), MLX 0.32.4, mlx-lm 0.32.2. Network about 3 MB/s.

## Measured on the real model, fresh install from the source ZIP
| Measure | Result |
|---|---|
| First launch, start to Studio answering | 939 s (15.6 min). Of that, 15 min 31 s was downloading the 2.78 GB base model on this connection; the rest took about 8 s, but the Python packages came from this Mac's package cache, so a Mac with an empty cache will spend longer on that step (not measured). The time is dominated by download speed. |
| Space used | Base model cache 2.78 GB (2.6 GB on disk), Python environment 392 MB, source about 100 MB |
| Restart with everything installed | 3 s until Studio answered |
| Model load and prefix cache (after the first run) | model 0.5 to 0.9 s, shared prompt prefix 1.8 to 2.0 s (2,373 tokens) |
| First generation after start (cold) | 10.1 s end to end |
| Later generations (model loaded) | about 7 s, one attempt when the first is valid |
| Peak memory | 3.07 to 3.41 GB |
| Base model integrity | 12 files verified against the recorded hashes (`data/model_manifest.json`, recorded from this complete download of the pinned revision) |
| Adapter integrity | all 5 files match the delivered release hashes; `adapters.safetensors` sha256 `9bc0ca10…abc9` |

## The 17 acceptance checks
| # | Check | Result |
|---|---|---|
| 1 | Fresh install from source ZIP | Passed (launch script path, see "Unverified" for the double-click step) |
| 2 | Model and adapter load | Passed, hashes verified |
| 3 | Launcher: preflight, dependency install, model download and verification, service start, health check | Passed via the launcher script |
| 4 | Real generation through the app | Passed: valid, one attempt, 7.9 s through the API |
| 5 | Validation and retry | Passed: a held out brief needed 2 attempts and ended valid; 44 run histogram 38 / 4 / 2 briefs on 1 / 2 / 3 attempts |
| 6 | Rendering | Passed (HTML produced for every valid output) |
| 7 | Desktop and mobile previews | Passed in a real browser (screenshots) |
| 8 | Export | Passed (HTML, JSON record, CSV and text run exports) |
| 9 | Programmatic call | Passed against the launched app |
| 10 | Custom brief evaluation | Passed after correcting my test file: CSV import, then a real run (1/1 valid, first attempt). The first attempt of this check failed because my test CSV had unquoted commas; the importer correctly accepted nothing and said why. |
| 11 | Live and recorded outputs clearly distinguished | Passed (labels asserted in API and shown in UI) |
| 12 | Blind comparisons | Passed: identities hidden, shuffled, early reveal refused (409), votes with reasons, reveal after voting |
| 13 | Original 44 benchmark reproduction | Passed: **38/44 first attempt, 43/44 final**, same as recorded. All 43 specifications produced are byte for byte identical to the recorded reference specifications. 453 s wall, median 8.4 s per brief, mean 1.18 attempts. The one failure was a subject line 85 characters long (limit 75). |
| 14 | Unchanged behavior against the original configuration | Passed: the identical result in 13 is the evidence that this application's engine behaves like the original scripts |
| 15 | Clear errors | Passed for incomplete briefs, empty input, invalid JSON, invalid specification, non-local requests, refused key upload |
| 16 | Clone from the repository and initialize from the docs | Passed on a separate Linux computer: fresh `git clone` of the private repository, 17 of 17 automated tests pass, adapter hash in the clone equals the release hash. The model run itself was done from the source ZIP on the Mac (the Mac has no usable Git). |
| 17 | No credentials or client data | Passed: repository scanned for token patterns (automated test); briefs are fictional |

## Original untuned model on the same 44 briefs (this application, this Mac)
First attempt valid 1/44, final 2/44, matching the recorded 1/44 and 2/44. 0/44 pass every check including coverage. All 44 briefs used all 3 attempts. 2,500 s wall (41.7 min), median 46.1 s per brief (the research recorded about 70 s on earlier hardware and runs). The most common failures: headline emphasis words not found in the headline (18 briefs), missing button label (15), missing required text fields, and JSON that does not parse.

Definitions: "valid" means structure and fact checks pass. "Fully valid" adds the coverage check that every required detail is used. Both are shown in the Evaluation Center. The recorded research figures use the first definition.

## Automated tests
`python -m pytest tests` runs 17 tests on any computer. They use a stand-in backend that replays recorded specifications, so they test Studio's code (API, validation, rendering, storage, blind mode, import, security headers, no credentials in the repository, and the external model protocol against a local mock server). They do not test the model. A browser test (`tests/ui_smoke.py`) drives every screen the same way.

## Unverified (not run, or not run on a real target)
- **Double-clicking the launcher in Finder, including the macOS Gatekeeper prompt.** The same script was run from a shell. The `.command` file is plain bash; the right-click Open step is standard but untested here.
- **`Veryn Model Studio.app`** wrapper (`scripts/make_app.sh`). Written, not built or opened.
- **A truly clean Mac.** The test Mac already had `uv` and a cached Python 3.11, so the launcher's installation of `uv` and Python from scratch was not exercised. The Mac's built in `python3` and `git` are placeholders that ask to install developer tools; the launcher is written to avoid them, and that is the reason it installs its own Python first.
- **Stalled or interrupted downloads.** The watchdog that restarts a stalled download is written and ran on an already complete cache only. Resume after a real interruption was not tested.
- **Low disk space, busy port and failure dialogs.** Code paths exist; they were not provoked on the Mac.
- **Other hardware and software:** Intel Macs (unsupported by design), 8 GB Macs, other macOS versions, Safari and Firefox (only Chrome and Chromium were used).
- **Configured external models against a real hosted service.** Only the protocol was tested against a local mock.
- **Hosted evaluation** was investigated in writing (`HOSTED_EVALUATION.md`) and not built or provisioned.
- **Cloning the private repository from a computer with Git** from the Mac itself (the Mac has no usable Git). The clone-and-run check was done on a separate Linux computer from the repository.
- **The five minute demo recording.** A script (`DEMO_SCRIPT.md`) exists; no video was made.
- **Creative quality.** Not assessed by this work; validity is not quality.
