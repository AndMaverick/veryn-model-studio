# Release notes

## 1.1.0

Release assurance and handover. No change to the model, the adapter or the research results.

- **Fixed:** the launch window said "Studio keeps running" even after a failed start. It now says the start failed.
- **Fixed:** a damaged model file is now removed and downloaded again automatically.
- **Added:** executive and engineering quickstarts, hardware and install guide, repository access guide (`docs/handover/`).
- **Added:** third party licenses (`THIRD_PARTY_LICENSES.md`) and a neutral license notice that defers to the written agreement.
- **Added:** Dreamforce 2027 comparison against the supplied Veryn emails, with the failure included (`docs/dreamforce/`).
- **Added:** demonstration video and the script that records it (`scripts/record_demo.py`).
- **Verified:** clean install, restart, crash recovery, offline start, interrupted download and `.app` build. See [docs/TESTING.md](docs/TESTING.md).

## 1.0.0

First release of Veryn Model Studio.

**What it is.** A local application around the verified V20n specialized model: create campaigns, compare models, run evaluations, understand how the model was built, and use the same engine through a local API.

**Model.** Ministral-3-3B-Instruct-2512 (4 bit MLX), pinned to revision `a962dcb09eee4169c890e544c9eb938f1113fdee`, with the delivered adapter `V20_r16_s8_l16_lr1e5_it600_prefix_v20` (sha256 verified at start). No retraining. The original technical package is preserved unchanged in `release_poc/`.

**Verified in this release.**
- Fresh install from the source ZIP on an Apple silicon Mac with a clean model cache: 15.6 minutes (download limited), 3 second restarts.
- The Original 44 benchmark rerun through this application: 38/44 first attempt and 43/44 final, with all 43 produced specifications identical to the recorded reference outputs. The untuned model on the same briefs: 1/44 and 2/44.
- Real generation about 7 seconds per email once loaded, 3.1 to 3.4 GB memory.
- 17 automated tests, a browser test of every screen, and the acceptance runs recorded in `results/`.

**Not verified.** See [docs/TESTING.md](docs/TESTING.md): the Finder double-click and Gatekeeper step, the `.app` wrapper, a Mac with nothing preinstalled, interrupted download resume, other hardware and browsers, real hosted external models, and a recorded demo.

**Known limits.**
- Validity is judged by code. Creative quality has not been independently assessed, for any model.
- Comparisons with other models in the research come from earlier variants and different conditions and are labeled as such.
- The model needs an Apple silicon Mac. Other computers can open the app and see recorded results, but cannot generate.
- Greedy decoding gives the same email every time for the same brief; "Try a variation" uses sampling and is not part of the benchmarked configuration.
- Hosted evaluation is documented, not built.

**Versioning.** The application version is in `studio/__init__.py`. Each saved record stores the application version, base model revision, adapter name and prompt version used to make it.
