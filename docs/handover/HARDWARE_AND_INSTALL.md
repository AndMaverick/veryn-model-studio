# Hardware requirements and installation

| | Minimum | Tested |
|---|---|---|
| Computer | Mac with Apple silicon (M1 or newer) | MacBook Air, Apple silicon, 16 GB |
| macOS | 13 or later | macOS 26.6 |
| Memory | 8 GB | 16 GB (3.1 to 3.4 GB used while generating) |
| Free disk | about 8 GB for the first launch | about 3.2 GB used afterwards (2.78 GB model plus the Python environment) |
| Network | internet for the first launch only | first launch 15.6 minutes on a 3 MB/s connection, almost all of it the model download |

The minimums are the launcher's own checks. Only the tested column has been run. Intel Macs, Windows and Linux cannot generate emails.

## Install
1. Get the release ZIP (or the repository) and unzip it anywhere you can write, for example your home folder.
2. Double-click `Launch Veryn Model Studio.command`.
3. If macOS blocks it: right-click the file, choose **Open**, then **Open**. If you downloaded the ZIP with a browser and macOS still refuses, open Terminal once and run `xattr -dr com.apple.quarantine <the unzipped folder>` (drag the folder onto the Terminal window to fill in the path), then try again.
4. Wait. The launcher installs a small tool called uv, creates a Python environment, installs packages, downloads the model and checks every file against a stored fingerprint. If the download is interrupted, run the launcher again and it resumes.
5. Studio opens in your browser at `http://127.0.0.1:8765`. It is only reachable from this Mac.

## Daily use
Start: double-click the launcher. Stop: double-click `Stop Veryn Model Studio.command`. Your saved campaigns, comparisons and evaluations are in `~/Veryn Model Studio Data`; deleting the folder resets Studio without touching the model.

## Uninstall
Delete the unzipped folder, `~/Veryn Model Studio Data` and `~/.cache/huggingface` (the model cache). The launcher also installs uv in `~/.local/bin`; remove it only if nothing else uses it.
