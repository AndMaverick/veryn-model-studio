# Veryn Model Studio

**Describe a campaign in plain language. A specialized model that runs on your own Mac designs the email.** Automatic checks compare the email with your prompt and flag what is missing or not in it. They catch many mistakes, not all, so read the email before you send it. You refine the result by talking to it.

![Veryn Model Studio](docs/img/hero.png)

> Version 1.2.0 · AndMaverick · local, experimental, evaluation release

## What it does

1. **Say what you want.** Paste a campaign prompt the way you would give it to a person, however long or messy.
2. **Watch it appear.** The prompt is read, the email is designed by the specialized model, automatic checks look for the wording, dates and links you gave and for numbers and links you did not give, and the finished email is rendered for desktop and mobile. The live clock shows exactly how long each request takes.
3. **Refine in conversation.** "Change the button and do not touch anything else." "Give me three substantially different directions." Each change is a new version; earlier ones are kept. A change that cannot be made cleanly is reported plainly and the current email is left alone.
4. **Compare and export.** Put the result beside a reference from another tool, rate it yourself, and export the HTML or a package for sending.

Everything runs on this computer: no cloud, no account, no API key.

<p align="center"><img src="docs/img/stages.png" width="48%" alt="Live stages while the email is made"> <img src="docs/img/reveal.png" width="48%" alt="The finished campaign"></p>

## Quick start

1. Download the source ZIP from the GitHub release and unzip it, or clone the repository.
2. Double-click **Launch Veryn Model Studio.command**. The first time, macOS may ask you to right-click and choose Open.
3. Paste a prompt on the entrance screen and press **Create the campaign**.

To try it without writing anything, choose one of the example prompts on the entrance screen, or paste one from [docs/EVALUATE_NOW.md](docs/EVALUATE_NOW.md). To stop it, double-click **Stop Veryn Model Studio.command**.

Needs a Mac with Apple silicon, macOS 13 or later, 8 GB of memory or more and about 8 GB of free disk for the first launch. The first launch also downloads the base model (2.78 GB, once).

## How it works, in 60 seconds

![Architecture](docs/img/architecture.svg)

| | |
|---|---|
| **Specialized model** | The tuned adapter (V20n) from the original research, unchanged. It designs the email: layout, colour, type, copy and button. |
| **Prompt reader** | The untuned base model reads a long free-form prompt into a brief. It was not trained for this task. |
| **Studio** | Checks, traces and labels. It applies what the model skipped, repairs a single bad value, validates, renders, and keeps the conversation. Anything it did, rather than the model, is labelled. |

The full account, including exactly which intelligence is in the model and which is application code, is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The adapter's SHA-256 is `9bc0ca1025f0cd55799e3efdeefe0555a7bb34284e7eab4802981a0a18c3abc9` and the Studio verifies it at every start.

## Creative gallery

Real outputs, each run once with default settings and no editing: [docs/gallery](docs/gallery/README.md). It is separate from the scientific evaluation below.

## Evaluate it now

Ready-to-paste campaign prompts and the requests to try on them: [docs/EVALUATE_NOW.md](docs/EVALUATE_NOW.md). Integration from a script: [docs/INTEGRATION.md](docs/INTEGRATION.md).

## Evidence

- [Release assurance report](docs/RELEASE_ASSURANCE.md): test results, adapter checksum, benchmark reruns, performance, installation, and what remains unverified. Every claim points to the evidence behind it.
- [Release notes](RELEASE_NOTES.md): what changed from 1.1 to 1.2, with measurements.
- [Testing record](docs/TESTING.md).

### Results from the research (recorded)

| 44 unseen briefs, same settings | Original Ministral | Specialized (V20n) |
|---|---|---|
| Valid on first attempt | 1 / 44 | 38 / 44 |
| Valid after up to 3 attempts | 2 / 44 (about 5%) | 43 / 44 (about 98%) |

The original research package, including the trained adapter and the reports, is unchanged in [`release_poc/`](release_poc/). Comparisons with a frontier model come from earlier model variants under different conditions and are not attributed to V20n; creative quality has not been independently rated for either model.

## Documentation

- Handover: [executive quickstart](docs/handover/EXECUTIVE_QUICKSTART.md), [engineering quickstart](docs/handover/ENGINEERING_QUICKSTART.md), [hardware and install](docs/handover/HARDWARE_AND_INSTALL.md), [repository access](docs/handover/REPOSITORY_ACCESS.md)
- [Architecture](docs/ARCHITECTURE.md), [integration guide](docs/INTEGRATION.md), [API](docs/API.md), [technical reference](docs/TECHNICAL_REFERENCE.md), [renderer audit](docs/RENDERER_AUDIT.md), [troubleshooting](docs/TROUBLESHOOTING.md)
- [Guide for everyday use](docs/GUIDE_ZEE.md), [guide for evaluation and comparison](docs/GUIDE_JAMES.md), [demonstration video](docs/video/Veryn_Model_Studio_Demo.mp4), [five minute demo script](docs/DEMO_SCRIPT.md)
- [Third party licenses](THIRD_PARTY_LICENSES.md), [notice](NOTICE.md)

## Repository layout

`studio/` engine, server and API. `web/` interface. `launch/` and `scripts/` launcher, preflight, model download and verification, acceptance and assurance runners. `data/` research evidence, build story, model manifest, sample prompts. `tests/` automated tests. `docs/` documentation and the creative gallery. `confidential/` campaign materials supplied for evaluation, kept out of every public presentation. `release_poc/` the original package, unmodified. `results/` recorded acceptance runs.

## Large files

The 58 MB adapter is committed as a normal file (under GitHub's limit). The base model is never stored here: it is downloaded at first launch from Hugging Face at a pinned revision (`a962dcb09eee4169c890e544c9eb938f1113fdee`) and checked against the hashes in `data/model_manifest.json`.

## Privacy

Studio listens on 127.0.0.1 only. Briefs, outputs and history stay in `~/Veryn Model Studio Data`. No credentials are in this repository.
