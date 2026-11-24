# Troubleshooting

**macOS will not open the launcher ("cannot verify the developer").** Right-click **Launch Veryn Model Studio.command**, choose Open, then Open. Once.

**"Studio runs the model on a Mac with Apple silicon."** The model engine needs an M1 or newer Mac. On other computers the app opens and shows recorded results, validation and rendering, but cannot generate.

**Not enough disk space.** The first launch needs about 8 GB free. Later launches need a few GB. Free space and start again; downloads resume.

**The model download stops or fails.** Check the internet connection and start the launcher again. It resumes. If the checksum check reports a mismatch, delete the folder `~/.cache/huggingface/hub/models--mlx-community--Ministral-3-3B-Instruct-2512-4bit` and relaunch.

**Port 8765 is in use.** Close the other program, or start with a different port: `STUDIO_PORT=8800 bash launch/launch.sh`.

**The page says "Model engine unavailable".** Hover the status in the top right for the reason. Usually the Python packages did not finish installing; run the launcher again and read `~/Veryn Model Studio Data/studio.log`.

**Generation says "ran out of memory".** Close large apps and retry. The model needs about 3.5 GB.

**A flagged result.** Not a fault: after three attempts the model could not satisfy every check. Open Attempts to see which. Adding the missing detail to the facts list usually fixes it.

**Where is my data?** `~/Veryn Model Studio Data/` (history, evaluations, comparisons, blind sessions, materials, log). Delete the folder to remove everything Studio stored. Nothing is sent anywhere.

**Reset completely.** Stop Studio, delete the `.venv` folder in the studio folder and `~/Veryn Model Studio Data`, launch again.
