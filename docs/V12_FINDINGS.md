# Version 1.2 findings: where creative weaknesses come from

This document traces each observed weakness in generated emails to the component responsible. It is separate from the phase one research, which is unchanged. No retraining was performed or assumed: the specialised adapter (V20n) is byte-identical to the one in 1.0 and 1.1 (sha256 `9bc0ca1025f0cd55799e3efdeefe0555a7bb34284e7eab4802981a0a18c3abc9`).

## Components

| Component | Model | Role |
|---|---|---|
| Interpreter | Untuned base model (Ministral 3B, 4 bit) | Reads a pasted prompt, extracts facts and instructions, plans revisions, proposes directions |
| Designer | Base model plus adapter V20n | Writes the email specification (copy, layout names, theme) |
| Studio rules | No model | Grounding, ledger, pinned wording, literal edits, directives, repair of enum, label length, list length and emphasis, validation, rendering |
| Renderer | No model | Turns the validated specification into table based email HTML with generated artwork |

## Weaknesses and their source

| Observed weakness | Responsible component | What 1.2 does about it | Remaining limit |
|---|---|---|---|
| Lost instructions (dates, button labels, addresses missing) | Interpreter extracted too few or too many facts; facts were flooded with build instructions | Ledger checks every required item against the prompt; build instructions are filtered as meta; each drop is reported | A fact the prompt never states cannot be recovered |
| Invented rules ("do not use X" that the prompt never said) | Interpreter | Prohibitions are kept only when a prompt sentence carries a negation and the same words | Subtle implicit prohibitions are not inferred |
| Over-long status labels, unknown hero layout names | Designer (adapter) | Studio repairs the label (rewrite, then clause, then deleting filler words) and maps an unknown layout name to the closest valid one; every repair is shown | Repaired labels are terser than a designer would write |
| Hero described as "dark" or "dramatic" in the layout field | Designer | Look is applied from the visual direction instead; layout name replaced | Look follows the supported theme options only |
| Repeated layouts and starfield artwork | Renderer (procedural art, limited section types) | Not changed in 1.2 | No logos, photography or custom imagery |
| Generic language | Designer, limited by the adapter's training distribution | Targeted rewrite of one element at a time | Quality is bounded by a 3B model |
| Extra buttons and links | Specification schema (one primary call to action, a fixed set of links) | Unsupported extras are reported, never silently dropped | Multiple call to action layouts are not supported |
| Revision redesigns the whole email | Earlier chat flow | A failed targeted edit leaves the current email unchanged; literal wording changes bypass the model | None known |
| Earlier palette or wording undone by a later revision | Studio memory | Pinned wording and palette replacement | None known |

## Method

Each weakness was reproduced with a recorded prompt, the chat record of the failing version was read, and the first stage at which the information diverged was identified. Results of the final runs are in `RELEASE_ASSURANCE.md`.
