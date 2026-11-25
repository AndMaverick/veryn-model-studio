# Veryn Model Studio: executive quickstart

One page. No technical knowledge needed.

## What this is
A private email-writing assistant that runs entirely on one Mac. You describe a campaign, it writes the email, and code checks every fact against your brief before you see it. Nothing leaves the computer: no account, no API key, no subscription.

## What you need
- A Mac with an Apple silicon chip (M1 or newer), macOS 13 or later, 8 GB of memory or more. A 16 GB MacBook Air is the only machine it has been tested on.
- About 8 GB of free disk space and an internet connection for the first launch only.

## Start it (about 15 minutes the first time, under a minute after that)
1. Download the release from the link you were given and open the folder.
2. Double-click **Launch Veryn Model Studio.command**. If macOS says it cannot verify the developer, right-click the file, choose **Open**, then **Open** again. You do this once.
3. Leave the window open while it sets itself up. When it finishes, your browser opens to Studio.
4. To stop it, double-click **Stop Veryn Model Studio.command**.

## The five minute tour
1. **Create a campaign.** Click **Try an example** to see a real email written in about ten seconds.
2. **Compare models.** Put the specialized model next to the untuned one on the same brief. The untuned model usually fails the checks; that is the finding.
3. **Blind mode.** Hide which model wrote which email and pick your favorite. The reveal comes after you choose.
4. **Run an evaluation.** Score the model on 44 briefs it never saw during training.
5. **Understand the model.** Plain-English research, how it was built and what it can and cannot do.

## What the results mean
- On 44 briefs the model had never seen, the specialized model passed every check on the first try 86% of the time and within three tries 98% of the time. The untuned model passed 2% and 5%.
- "Passes" means the facts are right, nothing was invented, nothing prohibited was said and the layout rules hold. It does not mean the email is the best possible creative. Judging creative quality is a human call, and the Blind mode is built for exactly that.

## If something goes wrong
Double-click **Stop Veryn Model Studio.command**, then launch again. Still stuck? See `docs/TROUBLESHOOTING.md`, or send the file `Veryn Model Studio Data/studio.log` from your home folder to Andrew.
