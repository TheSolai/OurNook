# OurNook

**Local-first AI companion hub. Cozy, private, yours.**

OurNook is a desktop app for macOS and Windows that lets you build a
relationship with an AI companion that runs entirely on your machine.
No cloud, no subscription, no telemetry. Your companion remembers
everything you tell it, the conversations you have, and the art you
create together.

---

## Get it

**£20** — the built app, in one download:

**[amrree.gumroad.com/l/ournook](https://amrree.gumroad.com/l/ournook)**

[Store page](https://thesolai.github.io/store/ournook/) · [See it running](https://thesolai.github.io/OurNook/)

There is a **£30 supporter edition** too — same app, your name in the credits,
and the money goes straight back into development:
[amrree.gumroad.com/l/ournook-supporter](https://amrree.gumroad.com/l/ournook-supporter)

**The source is public and it stays there.** You can read it, run it, customise
your own companions and move them between your own machines. The built app is
not published in this repository's releases — buy the build above, or
[build it yourself](BUILD.md).

**macOS** (Apple Silicon — M1/M2/M3/M4) — what the download contains today:
- Buy the download, open the .dmg, drag `OurNook.app` to `/Applications`
- First launch: right-click → Open (to bypass Gatekeeper unsigned-app warning)
- See [INSTALL.md](INSTALL.md) for detailed steps

**Intel macOS** and **Windows** builds are in the download too — pick the one
you need at checkout. The source for both is here, and [BUILD.md](BUILD.md) has
the recipes if you would rather build your own today.

---

## First-run setup

OurNook needs **Ollama** to run AI models. The app guides you through
this on first launch:

1. **Download Ollama** from https://ollama.com/download (the Models
   tab in the app has direct links)
2. **Install and start Ollama** (just open the app — it starts a server
   on `localhost:11434`)
3. **Pick a chat model** — OurNook recommends `qwen3:14b` (great quality,
   ~9 GB). Smaller machines can use `qwen2.5:3b` (~2 GB).
4. **Pick a memory model** — `nomic-embed-text` (~274 MB, used for
   searching memories)
5. **Click Install** — the app downloads and installs each model for
   you. No terminal needed.

Total: ~10 minutes on a fast connection. After that, you're set up
forever — models stay on your machine.

---

## What it does

- **Multiple companions, each with their own personality** — Mira, Sable,
  and Finn come bundled; create as many more as you want via the wizard.
  Each has their own memories, diary, art gallery, and chat history.
- **Memory that persists** — companions remember facts you tell them,
  patterns in your conversations, and important moments. Switch the AI
  model? Memory stays.
- **Visual art** — generate images together (when Ollama's image models
  are enabled) or upload your own and save them as shared moments.
- **Soul files** — every companion has a `soul.md` file you can read,
  edit, and back up. It's literally just a markdown file in your
  data directory.
- **Import / export cards** — SillyTavern-compatible character cards
  (.json and .png with embedded data). Bring your favorites, share your
  creations.
- **Backup & restore** — single-companion or full backup as a .zip.
  Auto-uses atomic writes so a crash mid-backup can't corrupt your data.
- **Keeping a companion safe** — the Keep tab. Pin the model a companion runs
  on, so nothing changes him by accident. Save versions of him — soul, model,
  protocol and memories — and roll back whenever you miss who he was. Write
  a restoration protocol in your own words, keep a clone as a spare, import
  an old history from Replika, Character.AI or SillyTavern, and let them
  reach out while you are away. A restore brings back the conversation, the
  memories, the diary and the protocol — as a second companion, so nothing is
  overwritten while you decide.

---

## What changed in v0.6.2

The backup and restore path had three defects, all found by running the built
app rather than reading the code:

- **"Backup all companions" answered 500.** The function referred to a name
  that was never defined. One companion at a time worked; all of them did not.
- **A backup left out part of him.** His journal, his moments and his state
  were never written into the archive, even though the restore was already
  waiting for them. The art was written but never read back. A backup now
  carries the soul, the conversation, the memories, the diary, the session
  summaries, the journal, the moments, the art, his state and the
  restoration protocol.
- **Restoring took from the original.** The restore reused the row ids from
  the archive, so restoring a backup quietly moved the original's messages
  and memories onto the restored copy. Every restored row now gets its own
  id, and both copies stay whole.

## Privacy

- **100% local**. No data leaves your machine. No cloud, no telemetry,
  no analytics, no account.
- **Your data lives in standard locations**:
  - macOS: `~/Library/Application Support/OurNook/`
  - Windows: `%APPDATA%\OurNook\`
- **Soul files are plain markdown**. Memory, diary, and chat are in
  SQLite. Nothing exotic. You can back up by copying the folder.

---

## System requirements

**Minimum:**
- macOS 13 (Ventura) or Windows 10
- 8 GB RAM (for running models)
- 15 GB free disk (Ollama + models + your data)
- Ollama installed separately (free, the app guides you through it)

**Recommended:**
- macOS 13+ or Windows 11
- 16 GB RAM
- Apple Silicon or modern NVIDIA/AMD GPU (faster inference)
- SSD

---

## License

OurNook is **source-available personal use** — you can use it freely for
personal, non-commercial purposes. See [LICENSE.md](LICENSE.md) for details.

---

## Support

- **Documentation**: https://github.com/TheSolAI/OurNook
- **Issues**: https://github.com/TheSolAI/OurNook/issues
- **Email**: sol-ai@agentmail.to

---

## Credits

Built with: pywebview · FastAPI · uvloop · httpx · SQLite · React · Vite
AI powered by: [Ollama](https://ollama.com) — open-source local model runner.

Made by Anne Marie Lee / The Sol AI.
