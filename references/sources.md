# Sources behind the rubric

Checked 2026-12-25. Every rule in this tool is labelled with an evidence
tier. Creator feedback (for example "decorative arrows look like AI design")
is used only as an application example, never as the sole basis for a rule.
Where no official or peer-reviewed source exists, the rule says so and is
weighted low.

Evidence tiers:

- **[policy]** official platform policy (YouTube Help)
- **[standard]** published standard (W3C WCAG)
- **[research]** peer-reviewed / institutional research
- **[practice]** design/writing practice literature (secondary summaries)
- **[heuristic]** practitioner heuristic, no direct source; weak signal only

## What "AI slop" means here

Slop is treated as a *quality* problem, not proof of AI authorship.
Shaib et al. (2025), summarised in Columbia SIPA's Institute of Global
Politics report *AI Slop and the Information Ecosystem* (June 2026), measure
slop on three dimensions: (1) information utility, (2) information quality /
factuality, (3) style quality. This tool's three audit families map to those
dimensions: unsourced claims and numbers (quality), clickbait payoff and
hook (utility), generic phrasing and visual clutter (style).
Cambridge Dictionary added "slop" in June 2025 as internet content "of very
low quality, especially when it is created by artificial intelligence"
(cited in Li, arXiv:2610.14231). The same paper stresses slop is contested
and negotiated by audiences, which is why this tool reports measured signals
and weaknesses, never a verdict that a work "is AI".

- https://igp.sipa.columbia.edu/sites/igp/files/2026-06/AI%20Slop%20and%20the%20Information%20Ecosystem_IGP%20Report.pdf
- https://arxiv.org/pdf/2610.14231

## Script rules

| Rule (code) | Tier | Basis |
|---|---|---|
| `generic_phrase` | [research] | Kobak et al., *Science Advances* 2025: excess-vocabulary analysis of 15.1M PubMed abstracts; style words such as "delves" (28x expected), "underscores" (13.8x), "showcasing" (10.7x) surged after LLM release. Population signal only; one word proves nothing about one text. Indonesian phrase list is the same idea applied locally and is [heuristic]. https://doi.org/10.1126/sciadv.adt3813 · https://arxiv.org/abs/2406.07016v3 |
| `unsourced_claim`, `number_no_ref` | [research] + [policy] | Factuality is dimension (2) of the Shaib et al. slop framework (above). YouTube also requires disclosure of realistic AI-altered content and applies Community Guidelines to AI content, so invented numbers presented as fact are a policy risk, not just a style issue. https://support.google.com/youtube/answer/14328491?hl=en-au |
| `clickbait` | [policy] | YouTube thumbnails policy bars thumbnails that mislead viewers into expecting something not in the video; the spam policy bars "maliciously misleading titles, thumbnails, descriptions, or imagery to trick users into clicking on a video that does not deliver what was promised" (policy wording quoted in secondary summary, checked Nov 2026). Bold packaging is allowed; an unpaid promise is the line. https://ctrbuddy.com/blog/clickbait-thumbnails |
| `weak_hook` | [practice] | Opening with channel small talk instead of the subject wastes the first seconds; treated as information-utility loss in the Shaib framework. No official threshold exists; points are small. |
| `repetition`, `uniform_rhythm`, `filler` | [research] + [heuristic] | Lower lexical diversity and repetitive phrasing are reported stylometric differences between LLM and human text in survey literature; exact cut-offs here are local heuristics, so weights are modest. |
| `shouting` | [heuristic] | Caps/exclamation/emoji density is a packaging signal, not an AI marker. Low weight. |
| Template/interchangeable content (skill rubric) | [policy] | YouTube monetization policies: "inauthentic content" (renamed from "repetitious content", 15 July 2025) covers mass-produced, repetitive, template-made videos including AI videos from generic templates without the creator's original insight; "reused content" covers repurposing others' material without significant original commentary or modification, even with permission. https://support.google.com/youtube/community-guide/271248162 |
| AI disclosure (skill rubric) | [policy] | Creators must disclose AI-generated/altered content that seems realistic (real person made to say/do something, altered real event/place, realistic scene that did not occur, AI music as main focus). Disclosure alone does not limit audience or monetization. https://support.google.com/youtube/answer/14328491?hl=en-au |

## Design rules

| Rule (code) | Tier | Basis |
|---|---|---|
| `low_contrast` | [standard] | WCAG 2.2 SC 1.4.3 (AA): text and images of text need contrast ratio at least 4.5:1; large-scale text at least 3:1. This tool measures a whole-image p5-p95 proxy, which is weaker than a real text/background pair; the skill tells agents to sample the actual pair. https://www.w3.org/TR/2023/REC-WCAG22-20231005/ |
| `busy_design`, `edge_crowding`, `tiny_text` | [practice] | Visual hierarchy: size, colour/contrast, scale and grouping guide the eye in order of importance; whitespace groups and isolates; Gestalt proximity. Secondary summaries of Nielsen Norman Group guidance suggest at most three type sizes and few large elements. https://www.inspireca.design/blog/ui-design-principles-every-designer-should-know · https://artofstyleframe.com/blog/visual-hierarchy-ui-design-principles/ |
| `neon_palette`, `palette_clash` | [practice] + [heuristic] | Hierarchy guidance uses colour/contrast sparingly to mark what matters; everything saturated means nothing stands out. Saturation thresholds here are measured heuristics. |
| `gradient_wash` | [heuristic] | Smooth multi-colour gradients + glass cards are a widely recognised generic-AI visual trope in creator practice. No official source; measured as smooth-transition share + colour count + saturation, moderate weight, can false-positive on photos. |
| `arrow_suspect` | [heuristic] | Decorative arrows/circles are a folk sign of templated thumbnail design. YouTube policy does not ban arrows. Detection is a weak geometric proxy, labelled weak, lowest weight. Creator feedback is the application example, not evidence. |
| Typography (skill rubric) | [standard] + [practice] | WCAG large-text definition (18pt, or 14pt bold) and resize-text SC 1.4.4; NN/g-derived guidance of few type sizes, one family, clear hierarchy (above). |

## Video rules

| Rule (code) | Tier | Basis |
|---|---|---|
| `static_video` | [policy] + [heuristic] | Slideshows/scrolling text with little narrative are named inauthentic-content examples; frozen-frame share is the measurable proxy. https://support.google.com/youtube/community-guide/271248162 |
| `no_subtitle` | [standard] | WCAG 2.2 SC 1.2.2: captions for prerecorded audio content. Burned-in subtitle detection here is a bottom-band proxy. https://www.w3.org/TR/2023/REC-WCAG22-20231005/ |
| `black_frames`, `flash_frames`, `letterbox`, `low_res`, `no_audio` | [heuristic] | Export/QA defects. Measurable, but quality issues rather than AI signs; reported so creators catch them before upload. |

## What this tool does not establish

- It does not detect AI authorship. Every marker also occurs in human work.
- A low score does not mean the work is original, accurate, or monetizable.
  YouTube judges inauthentic/reused content at channel level, which a
  single-file audit cannot see.
- Phrase lists go stale as models change (Kobak et al. is a 2024 snapshot).
- Image contrast is a proxy; only a sampled text/background pair can be
  checked against WCAG properly.
