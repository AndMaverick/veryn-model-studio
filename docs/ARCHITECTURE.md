# Architecture

Veryn Model Studio is a local application around one specialized model. This page separates what the model contributes from what the application contributes, so neither is credited with the other's work.

![Architecture](img/architecture.svg)

## In one paragraph

A person pastes a campaign prompt. An untuned copy of the base model reads it into a structured brief, and deterministic code traces every specific item back to the person's own words. The specialized model (the tuned adapter from the original research, unchanged) designs the email as a structured specification. Validation code checks every fact, link and claim, asks for another attempt when something fails, and reports plainly when it still fails. A renderer turns the specification into email HTML. Each valid change becomes a numbered version in a conversation. Comparison and evaluation tools sit beside the main path.

## Who does what

| Layer | Component | What it contributes | Trained for this task |
|---|---|---|---|
| Creative design | Specialized model: `mlx-community/Ministral-3-3B-Instruct-2512-4bit` plus adapter V20n | Chooses the layout pattern, section types, hero treatment, colours, typography, headline and body copy, and the call to action, as a JSON specification | Yes. This is the research result. |
| Prompt interpretation | Untuned base model (the same base weights, no adapter) | Reads a long free-form prompt into a brief, plans a requested change, proposes alternative creative directions, rewrites a single piece of copy when asked | No |
| Grounding | Studio code | Traces links, dates, colours, quoted wording and style words from the original prompt into the brief; recovers what the reader missed; removes what the prompt never supported | Not a model |
| Visual instructions | Studio code | Applies a requested hero treatment, colour or button label when the specialized model did not follow it, and labels each such change "applied by Studio" | Not a model |
| Repair | Studio code | Corrects a single out-of-range value the model wrote, and labels it "repaired by Studio" | Not a model |
| Validation | Research validators, unchanged | Fact, link, prohibited claim, structure and accessibility checks | Not a model |
| Rendering | Research renderer plus procedural artwork | Builds table-based email HTML for desktop and mobile | Not a model |
| Conversation | Studio code | Versions, rejected edits, brief, original and edited wording | Not a model |

## What the specialized model does and does not do

It designs. Given a brief it produces the specification that determines how the email looks and reads. It was trained on briefs in a fixed format, and it is evaluated on that format.

It does not read long prompts. Free-form prompts are read by the untuned base model, which is the reason the Studio needs two model passes for a conversational request. The specialized model also does not always follow a visual instruction in the prompt (for example "dark, dramatic hero"). When it does not, Studio applies the instruction and says so in the interface and in the record of the version.

## What is verified unchanged

- Adapter file `adapters.safetensors`, SHA-256 `9bc0ca1025f0cd55799e3efdeefe0555a7bb34284e7eab4802981a0a18c3abc9`. The Studio checks this at start and shows the result in the interface.
- Base model revision `a962dcb09eee4169c890e544c9eb938f1113fdee`.
- The research modules (specification schema, prompting, renderer, validators) are byte-identical to the research package. The test suite compares them.
- The generation routine is a line-for-line port of the research routine; the only additions are timing fields.

## A request, step by step

1. **Read.** The prompt reader returns a brief as JSON. Malformed output is repaired where the slip is mechanical (unescaped quotes, raw line breaks) and otherwise reported.
2. **Trace.** Each link, date, colour and quoted phrase is matched against the original text. Items the reader invented are removed. Items it missed are recovered.
3. **Ask or proceed.** If a required item such as a link or postal address is missing, Studio asks, or proceeds with clearly marked placeholders if the person chose that.
4. **Design.** The specialized model produces the specification. If it fails validation, further attempts are made up to the research limit.
5. **Apply and repair.** Visual instructions the model skipped are applied, and out-of-range values repaired, both labelled.
6. **Validate and render.** The specification is checked again and rendered.
7. **Remember.** The result is stored as a version. Later messages are planned against the current version with a scope (the whole email, the subject, the preview text, one section, the button, or new directions).

## Revisions

A targeted request changes only its target. If a targeted edit does not pass validation, the current email is kept, nothing else is touched, and the person is told why. A full redesign happens only when the person asks for one (Regenerate, The whole email).

## Local operation

Everything runs on the computer. Inference uses Apple MLX. No prompt, brief or output leaves the machine. The only network use is the one-time download of the base model, which can be pre-seeded for offline installs.
