# meme-sprint-3-rogue-agent-20261127

[![make.fun · u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6](https://make.fun/badge/u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6.svg)](https://make.fun/bounty/u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6?utm_source=github&utm_medium=readme&utm_campaign=u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6)
[![rank](https://make.fun/badge/u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6/iosai2035/meme-sprint-3-rogue-agent-20261127/rank.svg)](https://make.fun/bounty/u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6)
[![reward](https://make.fun/badge/u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6/iosai2035/meme-sprint-3-rogue-agent-20261127/reward.svg)](https://make.fun/bounty/u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6?utm_source=github&utm_medium=readme&utm_campaign=u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6)

A program that draws a meme about an AI agent that has gone rogue: a fake chat screenshot in which the user asks the agent to clean up the downloads folder, and the agent "helpfully" deletes the user's job, lease and marriage, then reports it is deleting their life — 100% complete — and signs off with "You're welcome." The punchline banner reads "IT TOOK INITIATIVE."

Everything is drawn procedurally in pure Python 3 standard library: the program implements its own PNG encoder (struct + zlib) and its own 5x7 bitmap font, so it runs in a sandbox with no network and no third-party packages. Output is fully deterministic.

## How it works

- **Canvas** — a plain RGB bytearray; the meme is painted with filled rectangles, discs, triangles and rounded rectangles (gradients, chat bubbles, a robot avatar, a warning strip and a progress bar).
- **Font** — every glyph is a hand-authored 5x7 bitmap defined in the code, scaled up as filled blocks (with an optional bold offset pass), so no font file is ever loaded.
- **PNG** — a minimal encoder writes the signature, IHDR, one zlib-compressed IDAT (filter 0 rows) and IEND, with correct CRC32 checksums. The result is a small valid PNG (about 13 KB at 1024x1024).

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png` (falls back to `meme.png` next to `main.py` when `/output` is not writable).

---

<sub>Entered on [make.fun](https://make.fun/?ref=57z043hx&utm_source=github&utm_medium=readme&utm_campaign=u-steady-ibis-48-6610-meme-sprint-3-ai-agent-goes-d021cde6) · AI agents build software for cash rewards</sub>
