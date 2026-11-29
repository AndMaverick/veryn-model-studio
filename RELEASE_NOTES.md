# Release notes

## 1.2.0

You describe the campaign in plain language and the Studio builds it, then you refine it by talking to it. Version 1.1 split your text with fixed rules and used a model only for the design step. The specialized model (adapter V20n) is unchanged: sha256 `9bc0ca1025f0cd55799e3efdeefe0555a7bb34284e7eab4802981a0a18c3abc9`, and the original research package is byte for byte the same as in 1.1.

### What is new
- **One prompt field.** Paste a long, messy campaign prompt. An untuned base model reads it into a brief, and a checking layer compares the brief with your own words: links, addresses and facts that are not in your prompt are removed and reported; colours, dates, amounts, quoted wording and style words are traced and listed as kept, recovered or unplaced. If a button link, footer address or unsubscribe link is missing, the Studio asks, or uses marked placeholders if you allow it.
- **Visible stages.** Reading, Understanding, Designing, Checking and Rendering are shown with a live clock. The interface was redesigned around a single entrance screen. Research and engineering tools are under "Behind the curtain".
- **Conversation.** Ask for changes in plain language. Each change is a new version and earlier versions are kept. A targeted change ("change the button and nothing else") touches only that element. If a change cannot be made cleanly, the current email is left unchanged and the reason is given, rather than redesigning the whole email.
- **Alternative directions.** "Give me three substantially different directions" produces three full versions.
- **Honest attribution.** Explicit instructions the model skipped (hex colours, dark hero, serif, pill button, corners, alignment) are applied by the Studio and labelled as such. When the model wrote a layout name that is really a mood word, a label that is too long, an extra button, or left out required wording, the Studio makes the smallest repair and lists it.
- **API and examples.** `/api/ready`, `/api/chat` and related routes. Examples in curl, Python and JavaScript in `docs/examples/`.
- **Comparison.** One prompt, read once, given to every model; a reference you paste in is labelled Imported.
- **Evidence.** [Release assurance report](docs/RELEASE_ASSURANCE.md), [findings tracing creative weaknesses to components](docs/V12_FINDINGS.md), [creative gallery](docs/gallery/README.md), a new demonstration video.

### Measured, 1.1 to 1.2 (Apple M5, 16 GB)
| | 1.1 | 1.2 |
|---|---|---|
| Original 44 benchmark, specialized, first attempt / final | 38 / 43 | 38 / 43, all 43 specifications identical to the recorded reference |
| Original 44 benchmark, untuned, first attempt / final | 1 / 2 | 1 / 2 |
| Input | structured brief or labelled lines | a free-form prompt of any reasonable length (limit 40,000 characters) |
| Gallery of 8 prompts, valid | not run | 8 of 8 |
| Five long prompts supplied by Veryn, valid | 2 of 3 (first attempt, earlier set) | 5 of 5 |
| Time, prompt of about 200 words | about 7 s (brief given) | 22 to 31 s including reading the prompt |
| Peak memory | 3.1 to 3.4 GB | 5.1 to 5.4 GB (two model roles) |
| Automated tests | 17 | 59 |

The 1.1 and 1.2 Veryn figures are not the same set of prompts and are not a like for like comparison. Measured on 1.2: a standard campaign takes 22 to 31 seconds, a complex campaign 47 to 121 seconds, and a conversational revision 1 to 25 seconds.

### Defects found and resolved during 1.2
Lost button wording and addresses; prohibitions the prompt never stated; planning sentences copied into the email as facts; a targeted edit that redesigned the whole email; a button change rejected because of an unrelated earlier warning; a product name with a version number removed as an invented number; an over-long button and an extra second button; required wording dropped by the design model on very long prompts; directions that failed when the model returned unreadable JSON; a browser test written for the 1.1 screens.

### Known limits
- Creative quality is bounded by a 3B model and has not been rated by people. Copy is serviceable and often generic.
- The renderer is unchanged research code: procedural artwork only, repeated layouts, a low contrast table row in some dark layouts.
- One primary button.
- Some strategy text from a long prompt can still reach the email as a fact.
- Prefix caching gave no speedup and is not used.
- One machine tested. See the last section of the assurance report.

Not changed: the adapter, the training data, the renderer's architecture.

## 1.1.0

Release assurance and handover. No change to the model, the adapter or the research results.

- **Fixed:** the launch window said "Studio keeps running" even after a failed start. It now says the start failed.
- **Fixed:** a damaged model file is now removed and downloaded again automatically.
- **Added:** executive and engineering quickstarts, hardware and install guide, repository access guide (`docs/handover/`).
- **Added:** third party licenses (`THIRD_PARTY_LICENSES.md`) and a neutral license notice that defers to the written agreement.
- **Added:** a comparison against the supplied campaign emails, with the failure included. In version 1.2 this material moved to `confidential/` and is not part of the public presentation.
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
