# Renderer and pipeline audit (version 1.2)

Question asked: is anything between the person's prompt and the finished email unnecessarily limiting what the specialized model can do? Each finding names the component responsible, the evidence, and what was done. Evidence from the delivered research package is marked as such. Live version 1.2 evidence is in `docs/V12_FINDINGS.md`.

## What each component does
| Step | Component | Model or code |
|---|---|---|
| Read the prompt | `studio/interpret.py` | Untuned Ministral 3B (4 bit) for reading, plus deterministic checks against the person's own words |
| Design the email | `studio/engine.py` | Ministral 3B 4 bit with the V20n adapter, unchanged, writes a JSON design specification |
| Validate and retry | `email_spec10.py` (research code) and `studio/engine.py` | Code. Up to three attempts, targeted feedback |
| Check explicit instructions | `studio/chat.py` `apply_directives` | Code. Colours, dark page or hero, serif, pill, corners, alignment, button wording. Every change is reported as made by the Studio |
| Render | `email_renderer11.py` (research code) | Code. Draws the specification as table based HTML with generated art |

No frontier model is called anywhere. The one optional outside call is a configured comparison endpoint, which is off unless a person adds it.

## Findings
1. **The specification vocabulary is the ceiling, not the model.** The renderer draws from a fixed vocabulary (the validator lists 13 hero variants; the recorded outputs use 6 patterns, 8 section types and the page tones light, warm and dark). Across the 43 valid recorded outputs from the research (`release_poc`), the hero variant is `minimal` in 19, `split` in 10 and `text` in 5; the font is `serif_headline` in all 43; the hero has no explicit background in all 43; the section count is 2 to 4. This is the measured source of "looks like a template" and it traces to the training distribution and the renderer vocabulary. **Evidence class: research package.**
2. **Creative direction was being lost before the model saw it** (version 1.1). The labelled-line reader dropped everything that was not a label. Fixed in 1.2: the model reads the prompt, a ledger traces colours, dates, quoted wording, links and style words into the brief, and anything the model dropped is recovered from the person's own sentence.
3. **The adapter does not reliably follow visual direction.** In the live 1.2 runs it often ignores "dark hero", exact hex colours and "serif". Version 1.2 adds the Studio applied directives so the visible result matches, and says so. This is a limit of the specialized model on instructions it was not trained on; it is reported, not hidden. No training was changed.
4. **A vocabulary slip causes invalid output.** One recorded evaluation failure (hero `variant: "dark"` three times) is the clearest case of a model result that is nearly right. Version 1.2 repairs exactly that class (a colour or mood word where a layout name belongs) after all attempts fail, re-validates everything and reports the repair.
5. **Section level edits were poorly constructed.** The 1.2 first live run showed single-section revisions writing the whole message into a headline. Cause: one rewrite instruction applied to every field with no field role or length limit. Fixed: one field at a time with its role and limit, a stricter retry, then fall back to redesigning the whole email.
6. **Hero art repeats.** The generated hero imagery is a procedural star field and wave art. It appeared in 4 of the 8 live version 1.2 emails inspected, regardless of brand. Cause: renderer art generator, not the model. Not changed in this release (a substantial renderer change); recorded as a limitation and a candidate next experiment.
7. **No logos or photographs.** The renderer supports real image assets (renderer 6 and later) but the Studio does not expose them and V20n was not trained to reference them. A person cannot add their logo. Candidate next step, needs a decision (it touches the schema).
8. **Single font choice.** `theme.font` is global; a mono request switches every heading.

## What was deliberately not changed
The adapter, the training data, the validators and the renderer code are byte for byte the research package versions. The adapter checksum is verified at every start.
