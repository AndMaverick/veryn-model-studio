# Creative gallery

Outputs from the Studio, each from one run with default settings. This gallery is separate from the scientific evaluation in the main README: it shows what the application produces, it is not a benchmark, and no human has rated these emails.

**How these were made.** The prompts are in [`data/sample_prompts.json`](../../data/sample_prompts.json) and are reproduced below exactly as sent. Each prompt was run once through the running application (`scripts/gallery_run.py`) on the Apple M5 test Mac described in [RELEASE_ASSURANCE.md](../RELEASE_ASSURANCE.md), with the pinned base model, the unchanged adapter V20n, greedy decoding, no retries and no hand editing. Every outcome is recorded, including the attempts the Studio itself made. All eight prompts produced an email that passes every automated check on this run. That is the whole set; nothing was left out. Earlier runs of the same prompts on earlier builds are not shown, and the section "Representative failures" lists what did not work.

**Reading the numbers.** "Valid" means the automated checks pass: structure, facts against the prompt, required wording and coverage. It does not mean the email is good. "Attempts" counts model attempts for the design step. "Time" is wall clock from submitting the prompt to a finished email, including reading the prompt.

Each email is shown at desktop (720 px) and phone (390 px) width, rendered from the saved HTML in [`emails/`](emails/). The record of each run is in [`summary.json`](summary.json).

## Enterprise announcement: security and compliance

<details><summary>Prompt as sent</summary>

```text
Brand: Northwind Identity, identity and access software for regulated enterprises. Audience: CISOs and heads of IT risk at banks and insurers with more than 5,000 employees. Goal: announce that Northwind Identity 4.0 now ships with continuous access reviews, which replace the quarterly review spreadsheet. Facts we can state: reviews run continuously and flag changes within 15 minutes; auditors get a read-only evidence export; it is generally available on March 3, 2027; it integrates with Okta and Microsoft Entra ID. Do not claim certifications we have not announced. Tone: precise, calm and authoritative, written for an executive who has read a hundred of these. Look: deep navy and a single signal green (#16A34A), serif headline, generous whitespace, no stock photos, no gradients. Button: Read the release brief, linking to https://example.com/northwind/release-brief. Footer: Northwind Identity, 200 Park Avenue, New York, NY 10166. Unsubscribe: https://example.com/northwind/unsub.
```
</details>

Valid: yes · attempts: 1 · time: 22 s · instructions applied by the Studio: accent colour #1e88c8 (the model chose #16A34A) · values repaired by the Studio: none

<img src="screens/g1_enterprise_announcement_desktop.png" width="48%" alt="Enterprise announcement: security and compliance, desktop"> <img src="screens/g1_enterprise_announcement_mobile.png" width="22%" alt="Enterprise announcement: security and compliance, phone">

HTML: [emails/g1_enterprise_announcement.html](emails/g1_enterprise_announcement.html)

## Product launch with a bold look

<details><summary>Prompt as sent</summary>

```text
We are launching Lumen Ledger, a close-management tool for finance teams, on April 8, 2027. Write the launch email for controllers at mid-market companies. It should feel confident and a little theatrical: a dark hero, one strong sentence, then three concrete benefits (a close checklist that tracks itself, variance notes written as you work, one-click audit packets). No exaggerated numbers and no claims about time saved, we have not measured that. Button text: See Lumen Ledger, link https://example.com/lumen/launch. Colours: ink black, warm ivory and one amber accent (#F59E0B). Company: Lumen Finance Inc., 88 Spring Street, Boston, MA 02108. Unsubscribe: https://example.com/lumen/unsub.
```
</details>

Valid: yes · attempts: 2 · time: 23 s · instructions applied by the Studio: accent colour #f5f0e6 (the model chose #F59E0B) · values repaired by the Studio: none

<img src="screens/g2_product_launch_desktop.png" width="48%" alt="Product launch with a bold look, desktop"> <img src="screens/g2_product_launch_mobile.png" width="22%" alt="Product launch with a bold look, phone">

HTML: [emails/g2_product_launch.html](emails/g2_product_launch.html)

**Targeted change on this email.** Instruction sent after the first design: *Change the CTA without touching anything else.* Version 2 differs from version 1 in the button text only (Book a private demo became See Lumen Ledger). Nothing else changed.

<img src="screens/g2_product_launch_desktop.png" width="31%" alt="Version 1"> <img src="screens/g2_product_launch_cta_revision_desktop.png" width="31%" alt="Version 2, button changed"> 

HTML: [version 1](emails/g2_product_launch.html), [version 2](emails/g2_product_launch_cta_revision.html)

## Conference invitation

<details><summary>Prompt as sent</summary>

```text
Meridian Summit 2027 is a two day conference on supply chain resilience, October 5 and 6, 2027 at the Harbor Convention Center in Rotterdam. Write the first invitation to operations and logistics executives at manufacturers. Speakers already confirmed: Dr. Annika Voss (Port of Rotterdam analytics) and Tomas Reyes (former COO, Calder Freight). Early registration is open until June 30, 2027. Make it feel like a serious invitation, not a sales pitch: restrained, editorial, deep teal and sand, plenty of space. Button: Reserve a place, linking to https://example.com/meridian/register. Organiser: Meridian Events BV, Wilhelminakade 91, 3072 AP Rotterdam. Unsubscribe: https://example.com/meridian/unsub.
```
</details>

Valid: yes · attempts: 1 · time: 21 s · instructions applied by the Studio: none · values repaired by the Studio: none

<img src="screens/g3_conference_desktop.png" width="48%" alt="Conference invitation, desktop"> <img src="screens/g3_conference_mobile.png" width="22%" alt="Conference invitation, phone">

HTML: [emails/g3_conference.html](emails/g3_conference.html)

## Lifecycle: renewal reminder

<details><summary>Prompt as sent</summary>

```text
Write a renewal reminder from Tidewater Analytics to account owners whose annual plan renews on January 15, 2027. Be warm but businesslike. Say what they have used this year only as a placeholder sentence because we do not have the numbers yet. Tell them nothing changes unless they want it to: the plan renews automatically at the current price, and they can change or cancel in Billing settings before January 8, 2027. Button: Review my plan, linking to https://example.com/tidewater/billing. Light background, one blue accent (#2563EB). Company: Tidewater Analytics Ltd, 14 Quay Street, Bristol BS1 4ST. Unsubscribe: https://example.com/tidewater/unsub.
```
</details>

Valid: yes · attempts: 1 · time: 17 s · instructions applied by the Studio: none · values repaired by the Studio: none

<img src="screens/g4_lifecycle_desktop.png" width="48%" alt="Lifecycle: renewal reminder, desktop"> <img src="screens/g4_lifecycle_mobile.png" width="22%" alt="Lifecycle: renewal reminder, phone">

HTML: [emails/g4_lifecycle.html](emails/g4_lifecycle.html)

## Ambitious creative treatment

<details><summary>Prompt as sent</summary>

```text
Atlas Robotics is unveiling the Atlas Field Series, autonomous inspection robots for energy infrastructure, at a private briefing on November 18, 2027 in Houston. The email should feel like opening a film, not a newsletter: a near black, cinematic hero, very large restrained type, a single electric cyan accent (#22D3EE), a short manifesto of three lines, and then a clear invitation. Do not mention prices or performance numbers. Audience: operations vice presidents at utilities and pipeline operators. Button: Request an invitation, linking to https://example.com/atlas/briefing. Company: Atlas Robotics Corp., 1200 Smith Street, Houston, TX 77002. Unsubscribe: https://example.com/atlas/unsub.
```
</details>

Valid: yes · attempts: 1 · time: 16 s · instructions applied by the Studio: none · values repaired by the Studio: none

<img src="screens/g5_ambitious_desktop.png" width="48%" alt="Ambitious creative treatment, desktop"> <img src="screens/g5_ambitious_mobile.png" width="22%" alt="Ambitious creative treatment, phone">

HTML: [emails/g5_ambitious.html](emails/g5_ambitious.html)

**Three directions from the same prompt.** Instruction: *Give me three substantially different creative directions.* The planner proposes three directions, and each is generated as a full version through the same design step and checks. The three are different in layout and colour; they share the specialised model's vocabulary and the same facts. They are not three different designers.

<img src="screens/g5_ambitious_directions_v2_desktop.png" width="31%" alt="Direction 1"> <img src="screens/g5_ambitious_directions_v3_desktop.png" width="31%" alt="Direction 2"> <img src="screens/g5_ambitious_directions_v4_desktop.png" width="31%" alt="Direction 3">

HTML: [direction 1](emails/g5_ambitious_directions_v2.html), [direction 2](emails/g5_ambitious_directions_v3.html), [direction 3](emails/g5_ambitious_directions_v4.html)

## Unseen B2B brief: webinar, plain prose, no labels

<details><summary>Prompt as sent</summary>

```text
Ledgerline makes accounts payable automation software for finance teams at companies with 200 to 2,000 employees. Write an email inviting finance directors and controllers to our webinar, Closing the Books in Three Days, on February 11, 2027 at 1:00 PM Eastern. Our customer success lead Priya Raman will walk through the month end checklist and answer questions live. Registration is free and a recording goes to everyone who signs up. I want it to feel calm, practical and credible, light background, teal (#0F766E) accents, no stock photos. The button should say Save my seat and go to https://example.com/ledgerline-webinar. We are at 410 King Street West, Toronto, ON M5V 1K4 and people can unsubscribe at https://example.com/unsub.
```
</details>

Valid: yes · attempts: 1 · time: 18 s · instructions applied by the Studio: none · values repaired by the Studio: none

<img src="screens/p2_unseen_webinar_desktop.png" width="48%" alt="Unseen B2B brief: webinar, plain prose, no labels, desktop"> <img src="screens/p2_unseen_webinar_mobile.png" width="22%" alt="Unseen B2B brief: webinar, plain prose, no labels, phone">

HTML: [emails/p2_unseen_webinar.html](emails/p2_unseen_webinar.html)

## Complex prompt with many creative requirements and exact wording

<details><summary>Prompt as sent</summary>

```text
Campaign: Harborpoint Security, Q1 product update for IT security leads.

Write it as a product update email. Audience is security and IT leads at regulated mid-size companies (finance, healthcare). Tone: serious, precise, quietly confident.

What to say:
1. Harborpoint Vault now supports hardware key sign-in on every plan.
2. Audit logs are kept for 400 days, up from 90 days.
3. The new admin console is generally available on March 9, 2027.

Exact wording that must appear: "hardware key sign-in", "400 days", "March 9, 2027".

Never say or imply: that Harborpoint prevents all breaches, or that it is certified under any standard we have not named.

Design: near-black hero (#0A0A0F) with a thin amber (#F5A524) accent line, monospace-feel eyebrow, display-scale headline, curved section edges, square corners everywhere else, left-aligned. Compact density. No illustrations, only type and shape.

Button: Read the release notes -> https://example.com/harborpoint/release
Footer company: Harborpoint Security Inc., 77 Dundas Street East, Toronto, ON M5B 1C3; unsubscribe https://example.com/harborpoint/unsub
```
</details>

Valid: yes · attempts: 1 · time: 21 s · instructions applied by the Studio: none · values repaired by the Studio: none

<img src="screens/p3_many_constraints_desktop.png" width="48%" alt="Complex prompt with many creative requirements and exact wording, desktop"> <img src="screens/p3_many_constraints_mobile.png" width="22%" alt="Complex prompt with many creative requirements and exact wording, phone">

HTML: [emails/p3_many_constraints.html](emails/p3_many_constraints.html)

## Long messy pasted instructions as a person would paste them from Claude

<details><summary>Prompt as sent</summary>

```text
ok here's what I need. email for Orbit Cloud (they sell managed kubernetes). going to platform engineers + CTOs at series B-D startups. goal is get them to book a 20 minute architecture review. 

stuff we can say: Orbit Cloud runs clusters in 14 regions. median cluster creation is under 4 minutes. SOC 2 Type II report available on request. free architecture review for new teams in March.

DON'T say anything about being cheaper than AWS or guarantees about uptime.

look: make it feel like a developer tool, dark mode, electric violet #7C3AED on near black, mono type for the eyebrow and numbers, big stat in the hero ("14 regions"), rounded cards, pill button. confident but not hypey. 

button: Book an architecture review  https://example.com/orbit/review
address 1 Market Street, Suite 400, San Francisco CA 94105 / unsub link https://example.com/orbit/unsub
```
</details>

Valid: yes · attempts: 1 · time: 19 s · instructions applied by the Studio: none · values repaired by the Studio: none

<img src="screens/p5_messy_pasted_desktop.png" width="48%" alt="Long messy pasted instructions as a person would paste them from Claude, desktop"> <img src="screens/p5_messy_pasted_mobile.png" width="22%" alt="Long messy pasted instructions as a person would paste them from Claude, phone">

HTML: [emails/p5_messy_pasted.html](emails/p5_messy_pasted.html)

## Representative failures and limits

These are real and are kept visible on purpose.

- **A long prompt can still fail validation.** A very long campaign prompt (about 5,000 tokens, several required phrases, a phone number and two buttons) was the least reliable case on the final build family. Across six earlier runs of that prompt on slightly different builds during this release it produced a valid email in 3; the other 3 failed because the 3B design model dropped required wording or wrote a long sentence into the button. The Studio now adds missing required wording word for word in a labelled text block and uses the button text from the prompt, and reports both. The run on the final build was valid. A repeat run is recorded in [RELEASE_ASSURANCE.md](../RELEASE_ASSURANCE.md). A failed email is shown as failed with its reasons and is never passed off as valid.
- **Renderer limits (not changed in 1.2).** The renderer is the research code and is frozen. It produces procedural artwork only, with no logos or photography, and some layouts repeat across emails. In some dark layouts a table row has weak contrast (see the white table row under the hero in direction 1 of [g5_ambitious](screens/g5_ambitious_directions_v2_desktop.png)).
- **Copy quality.** The design model is a 3B model. Copy is serviceable and on message, and it can read as generic. It is shorter and plainer than a frontier model's writing. The comparison against a reference written by Claude in one pass is in the demonstration video and is labelled Imported.
- **One primary button.** The specification supports one primary call to action. A prompt that asks for two buttons gets one, and the Studio reports the second as not available instead of silently dropping it.
- **Background facts leak into copy.** The prompt reader sometimes treats strategy sentences in a long prompt as facts to place in the email. The Studio filters most planning language, and some still gets through.
