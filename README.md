<p align="center">
  <img src="docs/logo.svg" alt="anti-ai-slop logo" width="160">
</p>

# anti-ai-slop

Audit a creator's **script, design, or video** for AI-slop signals before
upload. Output: a slop score, weakness-by-weakness findings with a concrete
fix for each, and a verdict — **AMAN** (safe) / **PERBAIKI** (fix first) /
**JANGAN UPLOAD** (do not upload). The creator learns exactly where the
weakness is.

Score = measured signals from the file + a sourced rubric
([references/sources.md](references/sources.md)). Every rule carries an
evidence tier: official platform policy, W3C standard, peer-reviewed
research, design practice, or plainly-labelled heuristic. Creator taste
examples (decorative arrows, neon gradients, glass cards) are application
examples, never the sole basis.

**This tool does not detect AI authorship.** Every marker also occurs in
human work. It measures quality signals: unsourced claims, generic phrasing,
unpaid clickbait, neon palettes, narrow contrast, frozen frames, missing
captions. A low score is not a monetization guarantee — YouTube judges
inauthentic/reused content at channel level.

## Install

Zero Python dependencies. Python 3.9+ for scripts; `ffmpeg`/`ffprobe` on
PATH for image and video audit.

```bash
git clone https://github.com/aaaaceng/anti_ai_slop
cd anti_ai_slop
python3 slop_audit.py examples/script-slop.txt
```

## Usage

```bash
python3 slop_audit.py script.txt                 # script audit (ID + EN)
python3 slop_audit.py thumbnail.png              # design audit
python3 slop_audit.py video.mp4                  # video audit
python3 slop_audit.py script.txt thumb.png video.mp4 --json
cat script.txt | python3 slop_audit.py - --lang en
```

Exit code: `0` AMAN, `1` PERBAIKI, `2` JANGAN UPLOAD — usable as a
pre-upload gate in scripts/CI.

### What is measured

- **Script**: generic AI phrase clusters (Indonesian + English), big claims
  and numbers with no named source, weak hook, clickbait the body does not
  pay off, repetition, uniform sentence rhythm, filler, caps/emoji shouting.
- **Design**: neon/saturated palette share, smooth gradient wash, clashing
  strong hues, contrast range vs WCAG 4.5:1 / 3:1, edge crowding, element
  density, tiny-component (small text) proxy, decorative-arrow heuristic
  (labelled weak).
- **Video**: frozen/static frame share and longest static stretch, black
  and flash frames, letterbox bars, subtitle presence (stream or burned-in
  proxy), silent/missing audio, low resolution, plus a visual audit of the
  middle frame.

## Example report (real output)

```text
Audit AI Slop: examples/script-slop.txt (text)
Skor slop: 88/100  ->  JANGAN UPLOAD
  words=148, sentences=10, sentence_len_cv=0.17
  -24 Kalimat generik khas AI
      ""di era digital ini", "tidak dapat dipungkiri", "penting untuk dicatat", ..."
      -> Ganti dengan kalimat spesifik dari pengalaman/datamu sendiri.
  -16 Clickbait yang tidak dibayar isi
      "rahasia, yang tidak diketahui, auto cuan, tanpa modal"
      -> Turunkan janji judul, atau buktikan di isi dengan data/langkah nyata.
  -6 Klaim besar tanpa sumber yang disebut [line 4]
      "Penelitian menunjukkan 95% orang gagal karena tidak tahu rahasia ini..."
      -> Sebut sumbernya (nama lembaga/tautan) atau lunakkan klaimnya.
  ...
```

Bundled examples, measured 2026-12-25:

| Example | Score | Verdict |
|---|---:|---|
| `examples/script-slop.txt` | 88 | JANGAN UPLOAD |
| `examples/script-clean.txt` | 6 | AMAN |
| `examples/design-slop.png` | 64 | JANGAN UPLOAD |
| `examples/design-clean.png` | 0 | AMAN |

Regenerate the designs with `python3 examples/make_examples.py` (Pillow).

## For AI agents

`skills/anti-ai-slop/SKILL.md` is an agent skill: measure with the CLI first,
then inspect visually and apply the sourced rubric for what measurement
cannot see (hierarchy, typography, icon quality, template feel, AI
disclosure), reporting measured and judgement findings separately.

## Honest limits

- Heuristics, not proof. Phrase lists go stale as models change.
- Image contrast is a whole-image proxy; a real WCAG check needs the actual
  text/background pair (the skill instructs agents to sample it).
- Gradient/arrow detection can false-positive on photos and busy art;
  both are labelled and weighted accordingly.
- Burned-in subtitle detection is a bottom-band activity proxy.
- Single-file audit cannot see channel-level template/reused patterns.

## License

MIT. Not affiliated with YouTube or Alight Motion. Policy summaries are
paraphrases; read the official pages in `references/sources.md` before
relying on them.
