# Dreamforce 2027 comparison

Three briefs rebuilt from James's Campaign #1 emails for Dreamforce 2027, run once each through the specialized model in Veryn Model Studio on the Mac it was built on (Apple silicon, 4-bit Ministral 3B base plus the V20n adapter). Nothing was retrained, tuned or retried to improve a result. Left column is the Veryn workflow email James supplied. Right column is what the Studio produced from the equivalent brief.

| Email | Result | Attempts | Generation time | Peak memory |
|---|---|---|---|---|
| 1 Opener | valid on first attempt | 1 | 18.8 s | 3.33 GB |
| 2 Deep dive | valid on first attempt | 1 | 16.0 s | 3.28 GB |
| 3 Close | **no valid output** after the 3 allowed attempts | 3 | 44.2 s | n/a |

Raw numbers: [results.json](results.json). Briefs: [briefs.json](briefs.json). Reproduce with `run_comparison.py`.

![Email 1](img/comparison_1.png)
![Email 2](img/comparison_2.png)
![Email 3](img/comparison_3.png)

## How to read this fairly

The two sides are not the same kind of thing. The Veryn emails are finished campaign assets: a logo, photographs, copy enriched from the event page, and several long modules. The Studio output is a structured design spec rendered by a fixed renderer from a short brief. It has no photography, no logo, and may use only the facts in the brief. So the comparison is about whether the specialized model produces a sound, on-brief starting layout quickly, not whether it replaces a finished campaign.

## Assessment

| Dimension | Finding |
|---|---|
| Instruction adherence | Strong on 1 and 2: required phrases present, exact CTA labels, no prohibited claims, footer correct. Email 3 failed validation three times. |
| Factual accuracy | Strong. Dates, location, keynote speakers and the 500+ session figure all match the briefs. No invented figures. In email 1 the model assigned "Data 360" and "Agentforce" cards to audience roles; this is a reasonable reading of the brief and not a new claim. |
| Brand consistency | Salesforce blue is used for the primary color and CTA. It does not carry the Dreamforce logo or photographic style, because the model cannot add them. |
| Visual hierarchy | Clear: hero, three-up cards, list, CTA. Email 1 is the strongest example. Email 2 has a decorative circle image and a short body, so it reads thinner than James's version. |
| Creative execution | Competent and clean, more templated than James's emails. Copy is plainer and shorter. It does not match the persuasive voice of the human-edited versions. |
| Rendering quality | No broken images or layout faults in the six frames captured. |
| Speed | 16 to 19 s for a valid email, against hours of manual build time for the supplied versions. |

## Meaningful shortcomings

1. Email 3 produced no valid email. **Precise cause (from the recorded attempts):** the brief itself was valid and no fact, required phrase or prohibited claim was at fault. Each of the three attempts failed the same schema check, `sections[0].variant must be one of [text, band, banner, stat, minimal, poster, split, framed, scene, stage, type, stat2, mark]`. The model wrote `"variant": "dark"` for the hero in all three attempts. The brief's visual direction began "Dark hero with Salesforce blue button...", and the model used the word "dark" as a layout variant, which is not one of the allowed values (`dark` is not a hero variant; the palette is set separately in the theme). The retry feedback named the invalid value, but the model repeated it, so the retries did not help. It also set `page: dark` and a teal primary (`#155e75`) rather than Salesforce blue, so the brief's color direction was missed as well. The attempt records are in [email3_attempts.json](email3_attempts.json).
2. Outputs are shorter and less persuasive than the human versions.
3. No imagery or logo, by design of the renderer.
4. Two valid results out of three is a small sample. It does not replace the 44-brief evaluation in `results/`.

## Where this points

Evidence supports these statements only:

- The email 3 failure is a vocabulary slip between a free-text direction ("dark hero") and a fixed layout vocabulary. Training examples built from Veryn's real briefs, where phrases like "dark hero" map to valid hero variants and a named palette, and examples of correcting an invalid variant after validator feedback, are the direct way to address it. The evidence for this is the three identical failures above. Whether it would fix every such case is not shown by one brief.
- Voice, module use and imagery gaps against James's emails are visible in the comparison. Training on Veryn's approved emails is the natural way to narrow them, but how far it would go has not been measured.
- A narrow, non-model alternative exists: a mapping step for known visual-direction words before validation. It was not built or tested here, and the adapter was not changed.

None of this has been started.
