# Evaluating and comparing models with Veryn Model Studio

## What you can do
- Run the shipped specialized model, the untuned base model, recorded reference outputs and outputs you import, on the same briefs, and see technical validity side by side.
- Run the original 44 held out benchmark and reproduce the headline numbers on your own machine.
- Import your own briefs (JSON, JSONL or CSV) and get first attempt validity, final validity, failure reasons, attempts, times and the full configuration.
- Drive everything from scripts through the local API.
- Run blind comparisons where identities are hidden and order is shuffled.

## Provenance labels
Every output carries one: **Live** (generated now on this computer), **Recorded** (shipped with the research), **Imported** (supplied by you), **Live, configured model** (an external model you configured). They are never merged.

## Evaluation Center
- **Quick check**: six briefs, a few minutes.
- **Original 44 benchmark**: the 44 held out briefs. Greedy decoding, seed 1234, the model chooses the pattern, up to three attempts. The recorded result was 38/44 first attempt and 43/44 final for the specialized model, and 1/44 and 2/44 for the untuned model. A run here records what it measured; compare it to those numbers yourself. After a specialized run, `acceptance` mode also compares each output with the recorded reference specification.
- **Custom**: import briefs. Columns for CSV: brand, audience, goal, facts (separate facts with a semicolon), must_include, cta_label, cta_url, footer_company, footer_address, unsubscribe_url, optionally brand_description, industry, tone, visual_brief, prohibited, missing_info, tags.

Metrics are computed from the run's records: briefs processed, first attempt valid, final valid, failure reasons, required fact adherence (all required phrases present and fully valid), attempts, median seconds, model and adapter versions, configuration and environment. Open any brief to see every attempt, the checks that failed and the raw model output. Export a run as JSON, CSV or a readable summary.

## What validity does and does not mean
Validity is judged by code: structure, text limits, required phrases present exactly, no invented numbers or prices, no prohibited phrases, no fabricated quotes. It does not say whether an email is good. Creative preference is a human judgment, kept separate in the blind mode. Do not read sticker frequency, color agreement or any other count as proof of creative quality; the research documents say the same.

## Comparing another model
Add an OpenAI compatible endpoint under the API (`POST /api/external-models`) with the name of an environment variable that holds the key, and start Studio with that variable set. The same prompt, validators and retry loop are applied, so results are comparable. Keys are never stored by Studio. This path has been tested against a local stand-in endpoint only (see TESTING.md).

## Importing materials
Understand > Materials. Choose the type (email, brief, app output, specialized output, ideal reference), brand, campaign and objective. Imports are stored apart from training and benchmark data and never train anything. An imported app output can appear next to model outputs in a comparison for the brief id you give.

## API
The service listens on 127.0.0.1 only. See API.md, `openapi.json`, and `docs/examples/`.
