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
| 10 | Custom brief evaluation | Passed after correcting the test file: CSV import, then a real run (1/1 valid, first attempt). The first attempt of this check failed because the test CSV had unquoted commas; the importer correctly accepted nothing and said why. |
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

## Release assurance run (version 1.1.0)
Run on the same Mac, in a scratch home with a restricted PATH (no `uv`, no model cache), by `queue` jobs recorded in `results/assurance/`.
| # | Check | Result |
|---|---|---|
| 1 | Clean install, first launch, nothing preinstalled | Passed, 734 s (download limited), Studio healthy |
| 2 | Real generation on that clean install | Passed, valid, 1 attempt, 18.6 s |
| 3 | Second launch while running | Passed, reuses the running instance |
| 4 | Shutdown | Passed |
| 5 | Restart after stop | Passed, 8 s |
| 6 | Relaunch after a crash (kill -9, stale pid file) | Passed, 9 s |
| 7 | Port used by another program | Passed in a second run with a real blocker: clear message. The first run did not start its blocker (test fault). Defect found and fixed: the window then still said "Studio keeps running". |
| 8 | Start with no network and a warm cache | Passed |
| 9 | Quarantine flag removal (Gatekeeper procedure) | Passed on a quarantined copy |
| 10 | `.app` wrapper builds, `plutil` valid, code signed (ad hoc) | Passed |
| 11 | Interrupted download resumes and verifies | Passed (interrupted at 70 s, completed, 12 files verified) |
| 12 | Damaged model file | Detected (rc 3). The first run could not change the file (read-only cache) and was invalid. Rerun on a copy: detected. Defect fixed: a damaged file is now removed and downloaded again automatically; tested on a corrupted copy, the repaired file hash matched the original (24 min on this connection). |
| 13 | Comparison on supplied campaign emails | Kept under `confidential/`: 2 of 3 valid first attempt |

## Unverified (not run, or not run on a real target)
- **The Gatekeeper dialog itself and a Finder double-click on a downloaded copy.** Gatekeeper only appears for files that arrive from the internet and are opened by hand. The shell path, the quarantine-removal command and the `.app` build were tested; the dialog was not seen. The documented steps are in `docs/handover/HARDWARE_AND_INSTALL.md`.
- **A truly clean Mac with a different account.** The scratch home had no `uv`, no Python and no model cache, but it ran on the same Mac with its system packages.
- **Low disk space and failure dialogs.**
- **Other hardware and software:** Intel Macs (unsupported by design), 8 GB Macs, other macOS versions, Safari and Firefox.
- **Configured external models against a real hosted service.** Only the protocol was tested against a local mock.
- **Hosted evaluation** was investigated in writing and not built.
- **Creative quality.** Not independently assessed; validity is not quality.

## Version 1.2.0
The full account, with the evidence file for each number, is in [RELEASE_ASSURANCE.md](RELEASE_ASSURANCE.md). In short:

| Check | Result |
|---|---|
| Original 44, specialized, through this application | 38/44 first attempt, 43/44 final, 43 specifications identical to the reference |
| Original 44, untuned | 1/44 first attempt, 2/44 final |
| Adapter checksum | unchanged, matches the delivered release |
| Automated tests | 59 pass (cloud Linux; not run on the Mac) |
| Browser tests | two pass without console errors |
| axe-core, WCAG 2 A and AA | no violations on six screens at two widths (automated only) |
| Gallery, 8 prompts | 8 of 8 valid |
| Veryn supplied prompts | 5 of 5 valid on the final build |
| Memory chain and 13 stress inputs | all valid or refused with a plain error |
| Warm run time, standard campaign | 22 to 31 s |
| Complex campaign | 47 to 121 s |
| Conversational revision | 1 to 25 s |
| Peak memory | 5.05 to 5.43 GB |

Unverified: independent review, human ratings, other hardware and browsers, JavaScript example against real inference, the Gatekeeper dialog.
