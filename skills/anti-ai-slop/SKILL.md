---
name: anti-ai-slop
description: Audit a creator's script, design/thumbnail, or video for AI-slop signals before upload. Use when asked to check whether content looks like AI slop, review a thumbnail/design, check a script for generic AI phrasing or unsourced claims, or QA a video. Produces a slop score, weakness-by-weakness findings with fixes, and a verdict AMAN / PERBAIKI / JANGAN UPLOAD. Heuristics with sourced rubric; never claims proof of AI authorship.
---

# Anti AI Slop Audit

Goal: the creator learns exactly where the weakness is, per section, with a
fix for each. Score = measured file signals + sourced rubric judgement.
Creator taste examples (decorative arrows, neon gradients, glass cards,
generic icons, messy fonts, invented data) are application examples only;
the rubric basis is `references/sources.md`. Read it before citing a rule.

## Workflow

1. **Measure first.** Run the CLI on every file given:
   `python3 slop_audit.py <script.txt|design.png|video.mp4> --json`
   Keep its score, metrics, and findings as the measured floor.
2. **Look yourself.** For images, view the design. For video, extract and
   view frames (start, middle, end, plus any flagged timestamp). For
   scripts, read the whole text, not only flagged lines.
3. **Apply the rubric below** for what measurement cannot see: hierarchy,
   typography, icon quality, template/interchangeable feel, disclosure.
4. **Report** in the format at the bottom. Separate measured findings from
   judgement findings, and label each judgement with its evidence tier
   ([policy] [standard] [research] [practice] [heuristic]).
5. **Never** say the work "is AI-generated" or "is human". Say which signals
   are present and what to fix. A low score is not a monetization guarantee:
   YouTube judges inauthentic/reused content at channel level.

## Rubric

### Script
- Generic AI phrasing clusters (delve/tapestry/underscore family in English;
  "di era digital ini", "tidak dapat dipungkiri", "penting untuk dicatat"
  in Indonesian). One phrase is nothing; clusters are the signal. [research]
- Claims and numbers without a named source = invented-data risk. Every
  number needs an origin the viewer could check. [research][policy]
- Title/hook promise must be paid off in the body with data or steps.
  Misleading packaging is a YouTube policy line, not a taste issue. [policy]
- Hook opens on problem/result/concrete number, not channel small talk.
  [practice]
- Repetition, uniform sentence rhythm, filler: vary length, cut repeats.
  [research][heuristic]

### Design / thumbnail
- Contrast: sample the actual text colour and its background; check WCAG
  4.5:1 body text, 3:1 large text. Do not rely on the CLI proxy alone.
  [standard]
- Hierarchy: one clear focal point, at most three type sizes, one font
  family, whitespace as grouping. Squint test: what stands out blurred must
  be what matters most. [practice]
- Palette: one accent, rest neutral. Neon saturation everywhere and
  clashing strong hues flatten hierarchy. [practice][heuristic]
- Generic-AI visual tropes: smooth multi-colour gradient wash, glassmorphism
  cards, generic stock-style icons, decorative arrows/circles pointing at
  nothing. Flag as [heuristic], suggest flat colour, real components,
  official icons, numbers/text instead of arrows.
- Margins: nothing important hugging the edges; small text must survive a
  phone screen. [practice]

### Video
- Frozen/static stretches, slideshow-with-little-narrative feel:
  inauthentic-content risk. [policy]
- Captions present (stream or burned-in), readable, synced. [standard]
- Export defects: black/flash frames, letterbox bars, low resolution,
  silent audio. [heuristic]
- Realistic AI-altered scenes/people/music disclosed per YouTube rules;
  disclosure alone does not hurt reach or monetization. [policy]
- Template check across the channel if several videos are given: if videos
  feel interchangeable, say so; that is judged channel-wide. [policy]

## Verdict and scoring

- CLI score is the measured floor. Judgement findings may raise the score;
  state by how much and why. Never lower it below the measured floor without
  naming the false positive.
- `AMAN` < 30 · `PERBAIKI` 30-59 · `JANGAN UPLOAD` >= 60.

## Report format

```
Skor slop: NN/100 -> AMAN|PERBAIKI|JANGAN UPLOAD
Terukur (CLI): <score>, <top metrics>
Kelemahan:
1. [bagian/lokasi] <kelemahan> [tier]
   Bukti: "<kutipan/metrik>"
   Perbaikan: <langkah konkret>
...
Yang sudah bagus: <sebut yang bersih, singkat>
Catatan batas: heuristik, bukan bukti AI; cek kebijakan platform terbaru.
```

Write in the creator's language. Be direct, name locations (line, timestamp,
corner of the design), and give a fix for every weakness. No weakness
without a fix, no fix without a weakness.
