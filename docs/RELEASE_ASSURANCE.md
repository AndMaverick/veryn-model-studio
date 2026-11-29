# Release assurance, version 1.2.0

Every claim below points to a file in this repository. Where something was not run or could not be verified, it says so in the last section. Research results from phase one are not touched by this report. The 1.2 findings are kept in [V12_FINDINGS.md](V12_FINDINGS.md).

**Test machine:** Apple M5, 16 GB memory, macOS 26.6, Python 3.11.18, MLX 0.32.4, mlx-lm 0.32.2 ([machine.txt](../results/assurance_12/machine.txt), [regression results](../results/assurance_12/regression_44_results.json)). One machine, one network, one account.

## 1. What each component does

| Component | Model | Role |
|---|---|---|
| Prompt reader | Untuned `mlx-community/Ministral-3-3B-Instruct-2512-4bit`, revision `a962dcb09eee4169c890e544c9eb938f1113fdee` | Reads the pasted prompt into a brief, plans revisions, proposes directions |
| Designer | The same base model with adapter V20n | Writes the email specification |
| Studio rules | No model | Grounding, ledger, pinned wording, literal edits, repairs, validation, versions, rendering |
| Renderer | No model | Table based email HTML (research code, unchanged) |

No hosted or frontier model is called by the application. The only network use is the one time download of the base model. `studio/compare.py` contains an optional OpenAI compatible endpoint that is off unless a person configures it; Claude is not configured and is never called by default. Reference emails written by Claude appear in comparisons only as pasted HTML labelled Imported.

## 2. Research integrity

| Check | Result | Evidence |
|---|---|---|
| Adapter unchanged | `adapters.safetensors` sha256 `9bc0ca1025f0cd55799e3efdeefe0555a7bb34284e7eab4802981a0a18c3abc9`, matching the delivered release; all five adapter files match | [regression results](../results/assurance_12/regression_44_results.json), check "adapter files match" |
| Original package intact | `release_poc` tree hash `a46768fafbbc8d806f4438628512bdc378208468` at v1.1.0 and at this release; `git diff v1.1.0 HEAD -- release_poc` is empty | `git rev-parse v1.1.0:release_poc` |
| Scope of engine changes | Application code changed in `studio/` (6 files); no research code, no training data, no adapter | `git diff --name-only v1.1.0 HEAD -- studio release_poc` |
| Original 44 benchmark reproduced through this application | Specialized: 38/44 first attempt, 43/44 final, all 43 produced specifications identical to the recorded reference specifications. Untuned: 1/44 first attempt, 2/44 final, 0/44 with every required fact present. Both equal the recorded headline | [regression log](../results/assurance_12/regression_44_final.log) |
| Greedy generation repeatable | Same brief twice gave identical specifications | same log |

The regression run was made on build 650. Later changes were in the conversation layer only (reading prompts, repairs after generation, tests); the engine path the benchmark uses (generate, validate, render) and the adapter were not changed after it. The adapter hash was re-read in the later runs.

## 3. Tests

- Automated tests: 59 pass (`python -m pytest tests`). They use scripted stand-ins for the models, so they test the Studio's own code and say nothing about model quality. They run on the build machine (cloud Linux). The Mac environment has no pytest, so these were not run there.
- Browser tests: `tests/ui_smoke.py` (structured screens) and `tests/ui_smoke_chat.py` (conversation, revision, directions, export, compare) pass with no console errors.
- Accessibility: axe-core 4.10.2 with WCAG 2.0 and 2.1 A and AA rules, on the entrance, the generating state, the result, Compare, Evaluate and Behind the curtain, at 1280 and 390 px wide: no violations ([axe_wcag_aa.json](../results/assurance_12/axe_wcag_aa.json), script `scripts/axe_check.py`). The run used the scripted stand-in server because it checks the interface, not the model. Automated checks find only part of the problems; no manual screen reader review was done.

## 4. Real inference results on the final build

| Run | Result | Evidence |
|---|---|---|
| Five Veryn supplied prompts (private; they are not published) | 5 of 5 valid. Studio repairs were needed on 2 (a layout name; button text plus required wording added in a labelled block) | [log](../results/assurance_12/veryn_five_final.log) |
| Gallery, 8 prompts, one run each | 8 of 8 valid | [log](../results/assurance_12/gallery_final.log), [gallery](gallery/README.md) |
| Conversation memory chain (6 steps) | All valid, nothing lost, nothing leaked between steps | [log](../results/assurance_12/memory_and_stress_final.log) |
| Stress (13 inputs) | Empty, whitespace, over the 40,000 character limit: plain English error with HTTP 400 or 413. One word and missing everything: the Studio asks questions instead of inventing. Contradictory, many links, brand guidelines, several products, unusual colour and font, HTML inside the prompt, messy paste: all valid | same log |
| Targeted changes | Changing only the button left every other element unchanged; a headline change, a palette change, a shorter subject line each applied as asked | same log, [gallery](gallery/README.md#product-launch-with-a-bold-look) |

The one long prompt that was unreliable earlier (see the gallery's failures section) was valid on the final build. Repeat runs of the same build are recorded below. Generation uses greedy decoding, so repeated runs of one prompt are expected to give the same email; repeats show that, not a pass rate.

Repeat on the same build, [log](../results/assurance_12/veryn_repeat_final.log): the long prompt three times, another prompt twice and a third once, 6 of 6 valid, and the long prompt gave the same repairs each time (button text from the prompt, required wording added in a labelled block). That is consistent with greedy decoding. Together with the first run, the long prompt was valid 4 of 4 times on the final build. That is a small sample from one build, not a guarantee.

## 5. Performance (Apple M5, 16 GB)

| Measure | Result | Evidence |
|---|---|---|
| Server ready, models not yet loaded | 1 s | [startup](../results/assurance_12/startup_restart_corrupt.txt) |
| First request including model load | 20.3 s | same |
| Warm restart after kill -9, conversations kept | 1 s, 23 of 23 conversations present | same |
| Prompt of about 200 words, six warm runs | 22.4 to 30.5 s from submit to finished email | [warm runs](../results/assurance_12/performance_warm_runs.log) |
| Of which prompt reading | 8.3 to 10.8 s | same |
| Of which design inference | 10.4 to 19.8 s, one to three model attempts | same |
| Render | under 0.1 s | same |
| Peak memory of the process | 5.05 to 5.43 GB | same |
| Complex campaigns (long prompts, up to about 4,900 tokens) | 47 to 121 s | [log](../results/assurance_12/veryn_five_final.log), [repeat](../results/assurance_12/veryn_repeat_final.log) |
| Conversational revisions | 1 to 25 s stated as the working range; the recorded six step chain took 1.0 to 14.1 s per change | [log](../results/assurance_12/memory_and_stress_final.log) |

Prefix caching was investigated without changing the adapter ([profile](../results/assurance_12/prefix_cache_profile.log)). Reusing the cached shared prefix gave no measurable speedup on four prompts (for example 85.6 s without and 90.5 s with the cache on the longest) and changed the generated email on two of the four. The cache is therefore not relied on for 1.2 and is described in `docs/TECHNICAL_REFERENCE.md`. Generation runs at about 36 to 43 tokens per second.

## 6. Engineering access

`docs/examples/curl_chat.sh` was run against the running application on the Mac with only curl and the system tools. It started a conversation, made a targeted button change, downloaded both versions as zips and showed a plain English error with HTTP 400 ([log, section "server for examples"](../results/assurance_12/regression_44_final.log)). The Python example (`docs/examples/chat.py`) ran against the real application earlier in this release and returned a valid email in 7.1 s. The JavaScript example (`docs/examples/chat.mjs`) was run only against the scripted server in the build environment because Node is not installed on the Mac; it was not run against real inference. Local network use only; the service listens on 127.0.0.1.

## 7. Installation and restart

| Check | Result | Evidence |
|---|---|---|
| Clean install from the source archive, first launch, base model download | Passed. Source archive of commit 1f6d47d (documents were completed afterwards), empty model cache and a new virtual environment, launcher script. 1,415 s until Studio answered, of which the 2.78 GB base model download took 1,409 s (network limited). First request after install: valid email in 18.5 s. Adapter checksum unchanged. Environment 396 MB, model cache 2.6 GB. Same Mac and account as the other tests, with its system tools and the `uv` tool already present | [log](../results/assurance_12/clean_install.log) |
| Restart after a hard kill | 1 s, conversations preserved | [startup](../results/assurance_12/startup_restart_corrupt.txt) |
| A damaged conversation file | The list still loads, and the damaged conversation reports "No such conversation" with HTTP 404 | same |
| States visible to the user | Reading, Understanding, Designing, Checking, Rendering shown with a live clock; screenshots in the README and gallery | `docs/img/stages.png` |

Installation steps from 1.1 that did not change (launcher, interrupted download resume, damaged model repair, `.app` build) are recorded in [TESTING.md](TESTING.md) for 1.1 and were not repeated for the 1.2 archive except as noted above.

## 8. Review of the release

This review was done by the author of the release, against the checklist below. It is not an independent review.

- Voice and credit: documents carry no first person or tool commentary and no credit to a model or assistant, other than the accurate provenance of the comparison reference emails.
- Private material: Veryn's supplied prompts and emails are only in `confidential/`. No public document, gallery page or log quotes them.
- Claims: each number in this report traces to a file named beside it.
- Defects found during this release and fixed: lost button wording and required items, invented prohibitions, planning sentences copied into the email as facts, whole-email redesigns on a failed targeted edit, a targeted button change rejected because of an unrelated earlier warning, an over-long button and an extra button on very long prompts, directions that depended on the model returning readable JSON. Each has an automated test or a recorded live run.

## 9. Not verified, and remaining defects

- No independent reviewer inspected this release.
- No human rated any generated email, so creative quality is unmeasured. Visual comparisons in the demonstration are the author's observation, kept separate from the automated checks.
- Copy quality is limited by a 3B model: serviceable, often generic.
- The renderer is frozen research code. It has procedural artwork only, repeated layouts and, in some dark layouts, a low contrast table row.
- Only one primary button is supported.
- The prompt reader sometimes treats strategy text as facts to place in the email; most planning language is filtered, some gets through.
- A complex campaign takes 47 to 121 seconds; a conversational revision takes 1 to 25 seconds.
- Starting with the network blocked was not re-verified for 1.2 (it was verified for 1.1).
- Unit tests were not run on the Mac. The JavaScript example was not run against real inference. One machine only; no Intel, 8 GB, other macOS version or other browser was tested.
- The Gatekeeper dialog and a Finder double click on a downloaded copy were not exercised (see TESTING.md).
