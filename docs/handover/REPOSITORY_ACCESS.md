# Getting the software to Zee and James

This describes the options. Nothing has been sent and no invitation has been issued.

## Option A: send the release file (no GitHub account needed)
Download `Source code (zip)` from the v1.0.0 (or later) release page and send it through your normal channel. Everything needed to run it is in the ZIP except the base model, which the launcher downloads. Simplest for a nontechnical user. No ongoing access to updates.

## Option B: invite them to the private repository
`https://github.com/AndMaverick/veryn-model-studio` is a private repository owned by a personal account.
1. Repository **Settings**, then **Collaborators**, then **Add people**.
2. Enter their GitHub username or the email on their GitHub account. They accept by email.
3. Permission: repositories owned by a personal account give invited collaborators write access (there is no read-only level). If read-only matters, use Option C.
4. They need a free GitHub account. To download the release they can use the website; to clone they need Git installed.
5. Remove access later in the same screen.

## Option C: move the repository to an organization
Create a GitHub organization (Veryn's or AndMaverick's), transfer the repository there (**Settings**, then **Danger Zone**, then **Transfer**) and invite people with the **Read** role. Costs nothing on the free plan for private repositories, and gives per-person read-only access.

## What not to share
No credentials are in the repository. The tests use a scripted stand-in model, not Veryn data. Do not add campaign material, customer lists or API keys to it.
