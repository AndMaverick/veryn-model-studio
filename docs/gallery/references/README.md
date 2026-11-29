# Reference emails

Single-pass reference emails for three of the gallery prompts (`g1`, `g3`, `g5` in `data/sample_prompts.json`). Each was written once by Claude directly from the same prompt text, as plain HTML, with no revision, no renderer, no validation step and no iteration. They are imported into comparisons and labelled Imported. They are not produced by a configured endpoint, and nothing in the Studio calls Claude.

They differ from the Studio's outputs in conditions: Claude wrote free-form HTML with no email-size limit, no automated checks and no retry rules, while the Studio designs a constrained specification that is validated and rendered. Compare the results with that in mind. They are included so the strongest alternative is visible beside the Studio's output, including where it is better.
