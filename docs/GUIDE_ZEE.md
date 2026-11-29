# Veryn Model Studio: a guide for everyday use

You do not need a terminal, an account or an API key. Everything runs on your Mac.

## Start it
1. Open the **veryn-model-studio** folder.
2. Double-click **Launch Veryn Model Studio.command**. If macOS says it cannot verify the developer, right-click the file, choose **Open**, then **Open** again. You only do this once.
3. The first time, Studio sets itself up and downloads the base model. Leave the window open; it tells you what it is doing. See "How long the first launch takes" in the README for the measured size and time.
4. Your browser opens to Studio. From the second launch on, it starts in about a second. The first request after starting takes a little longer because the models load then.

To stop it, double-click **Stop Veryn Model Studio.command**.

## Make a campaign
1. On the first screen there is one box. Type or paste what you want, the way you would explain it to a person. Long and messy is fine. Include the facts, dates, button wording, links and footer details you want used.
2. Press **Create the campaign**. You can also click one of the example prompts to see a real run without writing anything.
3. Watch the stages: Reading, Understanding, Designing, Checking, Rendering. A clock shows how long it has been running.
4. When it finishes, the email appears with **Desktop** and **Mobile** views, and a short note listing anything the Studio had to fix or could not use.

## How long it takes
These are measured times on an Apple M5 Mac with 16 GB of memory. Other Macs will differ.
- A standard campaign: 22 to 31 seconds.
- A complex campaign, such as a very long prompt with many required details: 47 to 121 seconds.
- A change to an existing email: 1 to 25 seconds.

Studio does one job at a time. If you send a second request while it is busy, it waits its turn.

## Changing the result
Keep talking to it in the same box. Each change becomes a new version, and earlier versions are kept so you can go back.
- "Change the button to Book a demo and do not touch anything else."
- "Make the headline shorter."
- "Give me a darker, more dramatic hero."
- "Keep the design but rewrite the messaging."
- "Give me three substantially different creative directions." You get three full emails to choose from.

If a change cannot be made cleanly, Studio tells you why and leaves your current email as it was. It does not quietly redo the whole email.

If you ask for something the email design cannot do, such as two main buttons or a logo, Studio says so. It supports one main button, and it does not make logos or photographs.

## Getting the email out
Under the email you can download the HTML, download a package (the HTML with its images as separate files), or copy the text. Everything you make is saved on your Mac only, in your list of conversations.

## What the checks do, and what they do not
After the model writes the email, Studio runs automatic checks. In plain terms:
- It looks for the exact words, dates, amounts and links you asked for, and tells you if one is missing.
- It looks for numbers, links and claims that are not in what you wrote, and takes them out or flags them.
- It checks that the layout fits the rules the email design allows.

The label **Valid: passes every check** means the email passed those automatic checks. It does not mean the email is correct, good, or ready to send. The checks can miss mistakes, and they cannot judge whether the writing is good or right for your audience.

**Flagged** means the model could not make an email that passes after three attempts. The page lists what failed. Do not send a flagged email.

Always read the whole email, and click every link, before you send it to anyone.

## Things that help
- Put every fact you want used in your prompt. The Studio does not know anything you did not write.
- Put dates, amounts, names and button wording that must appear word for word in quotation marks, or say "exactly as written".
- Give the footer address and the unsubscribe link. If you leave them out, Studio asks for them, or uses clearly marked placeholders if you allow it.
- Under **Behind the curtain** are the tools for comparing results and running evaluations. You do not need them to make a campaign.

If something does not work, see TROUBLESHOOTING.md.
