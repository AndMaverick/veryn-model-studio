# Veryn Model Studio: a guide for everyday use

You do not need a terminal, an account or an API key. Everything runs on your Mac.

## Start it
1. Open the **veryn-model-studio** folder.
2. Double-click **Launch Veryn Model Studio.command**. If macOS says it cannot verify the developer, right-click the file, choose **Open**, then **Open** again. You only do this once.
3. The first time, Studio sets itself up and downloads the base model. Leave the window open; it tells you what it is doing. See "How long the first launch takes" in the README for the measured size and time.
4. Your browser opens to Studio. From the second launch on, it starts in well under a minute and the model loads while you read the page.

To stop it, double-click **Stop Veryn Model Studio.command**.

## Make a campaign
1. Click **Create a campaign**, or **Try an example** on the home page to see a real run immediately.
2. Describe the campaign in your own words, or switch to **Brief form** and fill the fields. You can also pick a **verified sample brief** from the list.
3. Click **Generate campaign**. The model writes the design and copy, then code checks every fact against your brief. This takes about ten seconds once the model is loaded.
4. You get the subject line, preheader and the email, with **Desktop** and **Mobile** views.

## What the green and red labels mean
- **Valid: passes every check**: every required detail is present exactly as you wrote it, nothing was invented, nothing prohibited was said, and the layout rules hold.
- **Flagged**: the model could not produce a version that passes after three attempts. The page lists exactly what failed. A flagged email is never shown as a finished result.

## Changing the result
- **Regenerate** runs the same brief again. With the standard settings you get the same email back.
- **Try a variation** asks for a different take.
- **Edit** lets you change the specification; Studio re-checks and re-draws it. Your original is kept.
- **Download HTML**, **Copy the copy**, **Inspect specification**, **Attempts** (what the model tried and what the checks found) and **Export record** are under the preview.
- Everything you make is saved under **Saved** on the Campaign Studio page, on your Mac only.

## Things that help
- Put every fact you want used in the facts list. The model is not allowed to claim anything that is not there.
- Put dates, amounts and names that must appear word for word under "Must appear exactly".
- Anything marked **Recorded** was produced earlier and shipped with the research. Anything marked **Live** was produced just now on this computer. Studio never mixes them up.

If something does not work, see TROUBLESHOOTING.md.
