#!/usr/bin/env python3
"""anti-ai-slop: audit a creator's script, design, or video for AI-slop signals.

Heuristics only. This tool measures measurable signals (unsourced claims,
generic phrasing, neon palettes, frozen frames, ...) and reports where the
weakness is. It does NOT prove a work was made by AI, and a low score does
not prove a work is good. A human still has to look.

Zero Python dependencies. Image/video decoding uses ffmpeg/ffprobe if present.
"""
import argparse
import colorsys
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import Counter

VERSION = "0.1.0"

# ---------------------------------------------------------------- findings

CATALOG = {
    # code: (message_id, message_en, fix_id, fix_en)
    "generic_phrase": (
        "Kalimat generik khas AI",
        "Generic AI-style phrasing",
        "Ganti dengan kalimat spesifik dari pengalaman/datamu sendiri.",
        "Replace with a specific sentence from your own experience/data."),
    "unsourced_claim": (
        "Klaim besar tanpa sumber yang disebut",
        "Big claim with no named source",
        "Sebut sumbernya (nama lembaga/tautan) atau lunakkan klaimnya.",
        "Name the source (institution/link) or soften the claim."),
    "number_no_ref": (
        "Angka tanpa rujukan",
        "Number with no reference",
        "Tambahkan dari mana angka itu, atau hapus angkanya.",
        "Say where the number comes from, or remove it."),
    "weak_hook": (
        "Hook pembuka lemah",
        "Weak opening hook",
        "Mulai dari masalah/hasil/angka konkret, bukan basa-basi.",
        "Open with a concrete problem/result/number, not small talk."),
    "clickbait": (
        "Clickbait yang tidak dibayar isi",
        "Clickbait the content does not pay off",
        "Turunkan janji judul, atau buktikan di isi dengan data/langkah nyata.",
        "Lower the title's promise, or pay it off with real data/steps."),
    "repetition": (
        "Pengulangan kata/frasa",
        "Repeated words/phrases",
        "Potong pengulangan, satu ide cukup disebut sekali dengan tegas.",
        "Cut the repetition; state each idea once, firmly."),
    "uniform_rhythm": (
        "Ritme kalimat terlalu seragam",
        "Sentence rhythm is suspiciously uniform",
        "Variasikan panjang kalimat; kalimat pendek untuk penekanan.",
        "Vary sentence length; use short sentences for emphasis."),
    "filler": (
        "Kata pengisi/ragu berlebihan",
        "Excess filler/hedging words",
        "Hapus kata pengisi, langsung ke maksudnya.",
        "Delete filler words; get to the point."),
    "shouting": (
        "Huruf kapital/tanda seru/emoji berlebihan",
        "Excess caps/exclamation/emoji",
        "Satu penekanan cukup; sisanya biar isi yang bicara.",
        "One emphasis is enough; let the content speak."),
    "neon_palette": (
        "Palet neon jenuh berlebihan",
        "Oversaturated neon palette",
        "Turunkan saturasi, pakai satu aksen warna saja.",
        "Lower saturation; use a single accent color."),
    "gradient_wash": (
        "Gradien halus mendominasi (ciri visual AI generik)",
        "Smooth gradient wash dominates (generic AI look)",
        "Ganti latar gradien dengan warna datar/tekstur nyata.",
        "Replace the gradient background with a flat color/real texture."),
    "palette_clash": (
        "Warna-warna kuat saling tabrak",
        "Strong colors clash with each other",
        "Pilih 2-3 warna yang searah, sisanya netral.",
        "Pick 2-3 harmonious colors, keep the rest neutral."),
    "low_contrast": (
        "Rentang kontras sempit, teks berisiko tidak terbaca",
        "Narrow contrast range; text may be unreadable",
        "Naikkan beda terang-gelap antara teks dan latar.",
        "Increase the light/dark difference between text and background."),
    "edge_crowding": (
        "Elemen menempel tepi, tidak ada ruang napas",
        "Elements hug the edges; no breathing room",
        "Beri margin aman di semua sisi.",
        "Add a safe margin on all sides."),
    "busy_design": (
        "Desain terlalu ramai (kepadatan elemen tinggi)",
        "Design is too busy (high element density)",
        "Buang elemen yang tidak membantu pesan utama.",
        "Remove elements that do not serve the main message."),
    "arrow_suspect": (
        "Kemungkinan panah dekoratif identik desain AI (heuristik lemah)",
        "Possible decorative AI-style arrow (weak heuristic)",
        "Kalau memang ada panah dekoratif, buang. Penanda cukup nomor/teks.",
        "If there is a decorative arrow, remove it. Numbers/text are enough."),
    "tiny_text": (
        "Banyak komponen kecil, kemungkinan teks kecil berlebihan",
        "Many tiny components; likely too much small text",
        "Perbesar teks penting, hapus teks kecil yang tidak terbaca di HP.",
        "Enlarge key text; delete small text unreadable on a phone."),
    "static_video": (
        "Video diam/kaku terlalu lama",
        "Video is static/stiff for too long",
        "Gerakkan kamera/elemen, potong bagian mati.",
        "Move the camera/elements; cut dead sections."),
    "black_frames": (
        "Frame hitam berlebihan",
        "Too many black frames",
        "Periksa ekspor/render, buang bagian hitam yang tidak disengaja.",
        "Check the export/render; remove unintended black sections."),
    "letterbox": (
        "Bar hitam letterbox terdeteksi",
        "Letterbox black bars detected",
        "Ekspor penuh sesuai rasio platform (9:16 untuk Shorts/Reels).",
        "Export full-frame for the platform ratio (9:16 for Shorts/Reels)."),
    "no_subtitle": (
        "Tidak ada tanda subtitle (stream maupun teks bakar)",
        "No subtitle sign (neither stream nor burned-in text)",
        "Tambahkan subtitle; banyak penonton menonton tanpa suara.",
        "Add subtitles; many viewers watch muted."),
    "no_audio": (
        "Tidak ada audio / audio hampir senyap",
        "No audio / audio is nearly silent",
        "Periksa trek suara sebelum upload.",
        "Check the audio track before uploading."),
    "low_res": (
        "Resolusi rendah untuk platform sekarang",
        "Low resolution for current platforms",
        "Ekspor minimal 720p, idealnya 1080p.",
        "Export at least 720p, ideally 1080p."),
    "flash_frames": (
        "Frame putih menyilaukan mendadak",
        "Sudden blinding white flash frames",
        "Haluskan transisi, jangan menyilaukan penonton.",
        "Soften transitions; do not blind the viewer."),
}


class Report:
    def __init__(self, kind, target):
        self.kind = kind
        self.target = target
        self.findings = []
        self.metrics = {}

    def add(self, code, points, where="", evidence="", confidence="measured"):
        self.findings.append({
            "code": code,
            "points": round(points, 1),
            "where": where,
            "evidence": evidence[:160],
            "confidence": confidence,
        })

    @property
    def score(self):
        return min(100, round(sum(f["points"] for f in self.findings)))

    @property
    def verdict(self):
        s = self.score
        if s < 30:
            return "AMAN"
        if s < 60:
            return "PERBAIKI"
        return "JANGAN UPLOAD"

    def to_dict(self, lang="id"):
        out = []
        for f in sorted(self.findings, key=lambda x: -x["points"]):
            msg_id, msg_en, fix_id, fix_en = CATALOG[f["code"]]
            out.append({**f,
                        "message": msg_id if lang == "id" else msg_en,
                        "fix": fix_id if lang == "id" else fix_en})
        return {"tool": "anti-ai-slop", "version": VERSION, "kind": self.kind,
                "target": self.target, "score": self.score,
                "verdict": self.verdict, "metrics": self.metrics,
                "findings": out}

    def render(self, lang="id"):
        d = self.to_dict(lang)
        lines = []
        title = {"id": "Audit AI Slop", "en": "AI Slop Audit"}[lang]
        lines.append(f"{title}: {self.target} ({self.kind})")
        lines.append(f"Skor slop: {d['score']}/100  ->  {d['verdict']}"
                     if lang == "id" else
                     f"Slop score: {d['score']}/100  ->  {d['verdict']}")
        if self.metrics:
            lines.append("  " + ", ".join(f"{k}={v}" for k, v in self.metrics.items()))
        if not d["findings"]:
            lines.append("  Tidak ada sinyal slop terukur. Tetap cek manual."
                         if lang == "id" else
                         "  No measured slop signals. Still check manually.")
        for f in d["findings"]:
            loc = f" [{f['where']}]" if f["where"] else ""
            lines.append(f"  -{f['points']:.0f} {f['message']}{loc}")
            if f["evidence"]:
                lines.append(f"      \"{f['evidence']}\"")
            lines.append(f"      -> {f['fix']}")
        lines.append("Catatan: heuristik terukur, bukan bukti dibuat AI."
                     if lang == "id" else
                     "Note: measured heuristics, not proof of AI generation.")
        return "\n".join(lines)


# ---------------------------------------------------------------- text audit

GENERIC_PHRASES = [
    # Indonesian
    "di era digital ini", "di zaman modern ini", "tidak dapat dipungkiri",
    "penting untuk dicatat", "perlu diingat bahwa", "mari kita selami",
    "mari kita bahas lebih dalam", "sebagai kesimpulan", "kesimpulannya",
    "pada akhirnya", "dengan demikian", "oleh karena itu, penting",
    "memainkan peran penting", "peran yang sangat penting",
    "membuka peluang baru", "mengubah cara kita", "revolusi digital",
    "tahukah kamu", "apakah kamu tahu", "bayangkan jika", "pernahkah kamu",
    "dalam dunia yang serba cepat", "semakin berkembang pesat",
    "menjadi kunci utama", "solusi terbaik untuk", "cara ampuh",
    "jangan sampai ketinggalan", "simak sampai habis", "tonton sampai habis",
    "di video kali ini kita akan", "pada video kali ini",
    "halo semuanya kembali lagi", "jangan lupa like komen dan subscribe",
    "semoga bermanfaat", "terima kasih sudah menonton",
    # English
    "in today's fast-paced world", "in the digital age", "delve into",
    "it's important to note", "it is important to note", "furthermore,",
    "moreover,", "in conclusion", "game-changer", "game changer",
    "unlock the power", "unlock your potential", "revolutionize",
    "ever wondered", "have you ever wondered", "imagine a world",
    "plays a crucial role", "plays a vital role", "cutting-edge",
    "state-of-the-art", "leverage the power", "harness the power",
    "in this video, we will", "welcome back to the channel",
    "don't forget to like and subscribe", "without further ado",
    "let's dive in", "dive deep into", "the world of",
]

CLAIM_MARKERS = [
    "terbukti", "penelitian menunjukkan", "studi menunjukkan",
    "para ahli mengatakan", "para ahli sepakat", "dijamin", "100% berhasil",
    "100% ampuh", "paling ampuh", "paling efektif", "terbaik di dunia",
    "nomor satu", "no. 1", "satu-satunya cara", "rahasia yang",
    "studies show", "research shows", "scientists say", "experts agree",
    "proven to", "guaranteed", "the best in the world", "number one",
    "the only way", "secret that", "nobody tells you",
]

SOURCE_MARKERS = re.compile(
    r"https?://|menurut\s+[A-Z]|sumber\s*:|data\s+dari|survei\s+\w+|"
    r"laporan\s+\w+|\b(BPS|WHO|Kemenkes|Kemnaker|OJK|Bank Indonesia|"
    r"YouTube|Google|Statista|DataReportal|Tokchart|vidIQ)\b|"
    r"according to\s+[A-Z]|source\s*:|survey by|report by|"
    r"catatan (saya|pribadi)|saya catat|my own (notes|records|data)", re.I)

CLICKBAIT_MARKERS = [
    "rahasia", "yang tidak diketahui", "tidak akan percaya", "mengejutkan",
    "viral", "auto kaya", "auto cuan", "tanpa modal", "dalam semalam",
    "shocking", "you won't believe", "mind-blowing", "insane",
    "get rich", "overnight", "no one talks about", "banned",
]

FILLER_WORDS = [
    "pada dasarnya", "secara umum", "sebenarnya", "mungkin saja",
    "bisa dibilang", "kurang lebih", "dan lain sebagainya", "dan sebagainya",
    "basically", "actually", "literally", "just simply", "in order to",
    "due to the fact that", "a lot of", "very very",
]

HOOK_BASABASI = re.compile(
    r"^(halo|hai|hello|hi|welcome|selamat datang|assalamualaikum|"
    r"di video kali ini|pada video kali ini|in this video|"
    r"kembali lagi|jumpa lagi)", re.I)

NUMBER_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(%|persen|juta|miliar|ribu|"
                       r"million|billion|thousand|rupiah|dolar|dollar|rp|\$)?\b",
                       re.I)


def split_sentences(text):
    """Return [(line_no, sentence)]."""
    out = []
    for ln, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        for part in re.split(r"(?<=[.!?])\s+", line):
            part = part.strip()
            if len(part.split()) >= 2:
                out.append((ln, part))
    return out


def audit_text(text, target="<text>"):
    r = Report("text", target)
    low = text.lower()
    sentences = split_sentences(text)
    words = re.findall(r"[A-Za-zÀ-ÿ']+", low)
    r.metrics = {"words": len(words), "sentences": len(sentences)}
    if len(words) < 20:
        r.metrics["note"] = "text too short for reliable audit"
        return r

    # generic phrases
    hits = [(p, low.count(p)) for p in GENERIC_PHRASES if p in low]
    total = sum(c for _, c in hits)
    if total:
        r.add("generic_phrase", min(24, 4 * total),
              evidence=", ".join(f'"{p}" x{c}' if c > 1 else f'"{p}"'
                                 for p, c in hits[:6]))

    # claims + numbers without source, per sentence
    claim_pts = number_pts = 0
    for ln, sent in sentences:
        slow = sent.lower()
        has_source = bool(SOURCE_MARKERS.search(sent))
        if not has_source and any(m in slow for m in CLAIM_MARKERS):
            claim_pts += 6
            if claim_pts <= 18:
                r.add("unsourced_claim", 6, where=f"line {ln}", evidence=sent)
        nums = [m for m in NUMBER_RE.finditer(sent)
                if m.group(1) or len(m.group(0)) >= 3]
        if nums and not has_source:
            number_pts += 3
            if number_pts <= 12:
                r.add("number_no_ref", 3, where=f"line {ln}", evidence=sent)

    # hook: first sentence
    if sentences:
        ln, first = sentences[0]
        first_words = len(first.split())
        concrete = bool(NUMBER_RE.search(first)) or "?" in first or \
            bool(re.search(r"\b(satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|one|two|three|four|five|six|seven|eight|nine|ten)\b", first.lower())) or \
            any(w in first.lower() for w in
                ("gagal", "salah", "rugi", "berhenti", "jangan", "stop",
                 "wrong", "fail", "lose", "never"))
        if HOOK_BASABASI.search(first):
            r.add("weak_hook", 10, where=f"line {ln}", evidence=first)
        elif first_words > 28:
            r.add("weak_hook", 7, where=f"line {ln}",
                  evidence=f"({first_words} words) {first}")
        elif not concrete:
            r.add("weak_hook", 5, where=f"line {ln}", evidence=first)

    # clickbait vs payoff: markers in first 3 lines, specifics in body
    head = "\n".join(text.splitlines()[:3]).lower()
    cb = [m for m in CLICKBAIT_MARKERS if m in head]
    specifics = len(SOURCE_MARKERS.findall(text)) + \
        len(re.findall(r"\blangkah\s*\d|\bstep\s*\d", low))
    if cb and specifics == 0:
        r.add("clickbait", min(16, 6 * len(cb)),
              evidence=", ".join(cb[:5]))
    elif cb:
        r.add("clickbait", min(8, 3 * len(cb)), evidence=", ".join(cb[:5]))

    # repetition: repeated 4-grams and sentence starts
    grams = Counter(tuple(words[i:i + 4]) for i in range(len(words) - 3))
    repeated = [(g, c) for g, c in grams.items() if c >= 3]
    if repeated:
        repeated.sort(key=lambda x: -x[1])
        r.add("repetition", min(14, 4 * len(repeated)),
              evidence="; ".join(f'"{" ".join(g)}" x{c}'
                                 for g, c in repeated[:4]))
    starts = Counter(" ".join(s.lower().split()[:2]) for _, s in sentences)
    same_start = [(s, c) for s, c in starts.items()
                  if c >= 4 and len(sentences) >= 8]
    if same_start:
        r.add("repetition", 6,
              evidence="; ".join(f'"{s}..." x{c}' for s, c in same_start[:3]))

    # uniform rhythm
    lengths = [len(s.split()) for _, s in sentences]
    if len(lengths) >= 8:
        mean = statistics.mean(lengths)
        cv = statistics.pstdev(lengths) / mean if mean else 0
        r.metrics["sentence_len_cv"] = round(cv, 2)
        if cv < 0.30:
            r.add("uniform_rhythm", 8,
                  evidence=f"mean {mean:.0f} words/sentence, cv={cv:.2f}")

    # filler density
    filler = sum(low.count(f) for f in FILLER_WORDS)
    if filler >= 4:
        r.add("filler", min(10, 2 * filler), evidence=f"{filler} filler phrases")

    # shouting: caps words, !!!, emoji, hashtags
    caps = len(re.findall(r"\b[A-Z]{4,}\b", text))
    bangs = text.count("!!")
    emoji = len(re.findall(r"[\U0001F300-\U0001FAFF☀-➿]", text))
    hashtags = len(re.findall(r"#\w+", text))
    shout = caps + bangs * 2 + max(0, emoji - 3) + max(0, hashtags - 5)
    if shout >= 4:
        r.add("shouting", min(10, shout),
              evidence=f"caps={caps} !!={bangs} emoji={emoji} hashtags={hashtags}")
    return r

# ---------------------------------------------------------------- image audit

def _ffmpeg():
    return shutil.which("ffmpeg")


def load_pixels(path, max_side=384):
    """Decode any image to (w, h, [(r,g,b),...]) via ffmpeg -> PPM."""
    ff = _ffmpeg()
    if not ff:
        raise RuntimeError("ffmpeg not found; image/video audit needs ffmpeg")
    cmd = [ff, "-v", "error", "-i", path,
           "-vf", f"scale='min({max_side},iw)':-2", "-frames:v", "1",
           "-f", "image2pipe", "-vcodec", "ppm", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    return parse_ppm(raw)


def parse_ppm(raw):
    # P6 header: magic, width, height, maxval, single whitespace, binary RGB
    parts = []
    i = 0
    while len(parts) < 4:
        while i < len(raw) and raw[i:i+1].isspace():
            i += 1
        if raw[i:i+1] == b"#":
            while i < len(raw) and raw[i] != 10:
                i += 1
            continue
        j = i
        while j < len(raw) and not raw[j:j+1].isspace():
            j += 1
        parts.append(raw[i:j])
        i = j
    i += 1  # single whitespace after maxval
    if parts[0] != b"P6":
        raise RuntimeError("could not decode image (ffmpeg PPM failed)")
    w, h = int(parts[1]), int(parts[2])
    data = raw[i:i + w * h * 3]
    px = [(data[k], data[k + 1], data[k + 2]) for k in range(0, len(data) - 2, 3)]
    return w, h, px


def luminance(px):
    return [(0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0 for r, g, b in px]


def audit_pixels(w, h, px, target, kind="image"):
    r = Report(kind, target)
    n = len(px)
    if n == 0 or w < 8 or h < 8:
        r.metrics["note"] = "image too small"
        return r
    hsv = [colorsys.rgb_to_hsv(r_ / 255, g / 255, b / 255) for r_, g, b in px]
    lum = luminance(px)

    neon = sum(1 for _, s, v in hsv if s > 0.85 and v > 0.75) / n
    saturated = sum(1 for _, s, v in hsv if s > 0.6 and v > 0.35) / n
    r.metrics["neon_share"] = round(neon, 3)
    r.metrics["saturated_share"] = round(saturated, 3)
    if neon > 0.18:
        r.add("neon_palette", min(20, neon * 55),
              evidence=f"neon pixels {neon:.0%} of image")
    elif saturated > 0.55:
        r.add("neon_palette", 8, evidence=f"saturated pixels {saturated:.0%}")

    # gradient wash: many unique colors + smooth neighbour transitions
    unique = len({(r_ >> 4, g >> 4, b >> 4) for r_, g, b in px})
    smooth = diffs = 0
    for y in range(h - 1):
        base = y * w
        for x in range(w - 1):
            for b in (px[base + x + 1], px[base + w + x]):
                a = px[base + x]
                d = abs(a[0]-b[0]) + abs(a[1]-b[1]) + abs(a[2]-b[2])
                diffs += 1
                if 1 < d < 42:
                    smooth += 1
    smooth_share = smooth / max(diffs, 1)
    r.metrics["unique_colors_q"] = unique
    r.metrics["smooth_gradient_share"] = round(smooth_share, 3)
    if smooth_share > 0.22 and unique > 500 and saturated > 0.25:
        r.add("gradient_wash", min(16, smooth_share * 30),
              evidence=f"smooth transitions {smooth_share:.0%}, {unique} color buckets")

    # palette clash: two opposite hues both strong
    hue_bins = [0] * 12
    sat_total = 0
    for hh, s, v in hsv:
        if s > 0.55 and v > 0.3:
            hue_bins[int(hh * 12) % 12] += 1
            sat_total += 1
    if sat_total > n * 0.15:
        shares = [c / sat_total for c in hue_bins]
        clash = max(min(shares[i], shares[(i + 6) % 12]) for i in range(6))
        strong_hues = sum(1 for s_ in shares if s_ > 0.12)
        r.metrics["strong_hues"] = strong_hues
        if clash > 0.16 and strong_hues >= 4:
            r.add("palette_clash", 12,
                  evidence=f"{strong_hues} strong hues, opposite pair {clash:.0%}")
        elif strong_hues >= 6:
            r.add("palette_clash", 8, evidence=f"{strong_hues} strong hues")

    # contrast range (proxy; WCAG needs text/bg pair, see references)
    sl = sorted(lum)
    p5, p95 = sl[int(n * 0.05)], sl[int(n * 0.95)]
    ratio = (p95 + 0.05) / (p5 + 0.05)
    r.metrics["contrast_p5_p95"] = round(ratio, 2)
    if ratio < 3.0:
        r.add("low_contrast", 14,
              evidence=f"p5-p95 contrast {ratio:.1f}:1 (WCAG large text needs 3:1, body 4.5:1)")
    elif ratio < 4.5:
        r.add("low_contrast", 7,
              evidence=f"p5-p95 contrast {ratio:.1f}:1 (WCAG body text needs 4.5:1)")

    # edge density / busy + border crowding + diagonal (arrow) heuristic
    edge = [[0] * w for _ in range(h)]
    diag = horiz = vert = edges = 0
    warm_sat = sum(1 for hh, s, v in hsv
                   if (hh < 0.09 or hh > 0.95) and s > 0.7 and v > 0.5) / n
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            gx = lum[y * w + x + 1] - lum[y * w + x - 1]
            gy = lum[(y + 1) * w + x] - lum[(y - 1) * w + x]
            mag = math.hypot(gx, gy)
            if mag > 0.18:
                edge[y][x] = 1
                edges += 1
                ang = abs(math.degrees(math.atan2(gy, gx))) % 180
                if 30 < ang < 60 or 120 < ang < 150:
                    diag += 1
                elif ang < 15 or ang > 165:
                    horiz += 1
                elif 75 < ang < 105:
                    vert += 1
    edge_share = edges / n
    r.metrics["edge_density"] = round(edge_share, 3)
    if edge_share > 0.16:
        r.add("busy_design", min(16, edge_share * 70),
              evidence=f"edge density {edge_share:.0%}")

    m = max(2, int(min(w, h) * 0.03))
    border_px = border_edge = 0
    for y in range(h):
        for x in range(w):
            if x < m or x >= w - m or y < m or y >= h - m:
                border_px += 1
                border_edge += edge[y][x]
    border_share = border_edge / max(border_px, 1)
    r.metrics["border_edge_share"] = round(border_share, 3)
    if border_share > 0.08 and border_share > edge_share * 0.85:
        r.add("edge_crowding", 10,
              evidence=f"border edge density {border_share:.0%} vs overall {edge_share:.0%}")

    if edges > 200:
        diag_share = diag / edges
        r.metrics["diagonal_edge_share"] = round(diag_share, 3)
        r.metrics["warm_saturated_share"] = round(warm_sat, 3)
        # elongated warm component spanning much of the frame = arrow-like
        step_a = max(1, w // 192)
        gw_a, gh_a = w // step_a, h // step_a
        warm = [[0] * gw_a for _ in range(gh_a)]
        for gy_ in range(gh_a):
            for gx_ in range(gw_a):
                hh, ss, vv = hsv[(gy_ * step_a) * w + gx_ * step_a]
                if (hh < 0.09 or hh > 0.95) and ss > 0.7 and vv > 0.5:
                    warm[gy_][gx_] = 1
        seen_a = [[False] * gw_a for _ in range(gh_a)]
        arrow_like = False
        for sy in range(gh_a):
            for sx in range(gw_a):
                if warm[sy][sx] and not seen_a[sy][sx]:
                    stack, cells = [(sx, sy)], []
                    seen_a[sy][sx] = True
                    while stack:
                        cx, cy = stack.pop()
                        cells.append((cx, cy))
                        for dx in (-1, 0, 1):
                            for dy in (-1, 0, 1):
                                nx, ny = cx + dx, cy + dy
                                if 0 <= nx < gw_a and 0 <= ny < gh_a and \
                                        warm[ny][nx] and not seen_a[ny][nx]:
                                    seen_a[ny][nx] = True
                                    stack.append((nx, ny))
                    xs = [c[0] for c in cells]
                    ys = [c[1] for c in cells]
                    bw, bh = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
                    fill = len(cells) / (bw * bh)
                    if bw > gw_a * 0.35 and bh > gh_a * 0.25 and fill < 0.4:
                        arrow_like = True
        r.metrics["arrow_like_component"] = arrow_like
        if arrow_like or (diag_share > 0.42 and warm_sat > 0.04):
            r.add("arrow_suspect", 6,
                  evidence=f"elongated warm diagonal component, diagonal edges {diag_share:.0%}",
                  confidence="weak-heuristic")

    # tiny components on downscaled edge map -> small-text proxy
    step = max(1, w // 160)
    gw, gh = w // step, h // step
    grid = [[0] * gw for _ in range(gh)]
    for gy_ in range(gh):
        for gx_ in range(gw):
            grid[gy_][gx_] = edge[gy_ * step][gx_ * step]
    seen = [[False] * gw for _ in range(gh)]
    tiny = 0
    for sy in range(gh):
        for sx in range(gw):
            if grid[sy][sx] and not seen[sy][sx]:
                stack, size = [(sx, sy)], 0
                seen[sy][sx] = True
                while stack:
                    cx, cy = stack.pop()
                    size += 1
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < gw and 0 <= ny < gh and \
                                grid[ny][nx] and not seen[ny][nx]:
                            seen[ny][nx] = True
                            stack.append((nx, ny))
                if 2 <= size <= 40:
                    tiny += 1
    r.metrics["tiny_components"] = tiny
    if tiny > 220:
        r.add("tiny_text", min(12, tiny / 30),
              evidence=f"{tiny} tiny components (small-text proxy)",
              confidence="proxy")
    return r


def audit_image(path):
    w, h, px = load_pixels(path)
    return audit_pixels(w, h, px, path, "image")


# ---------------------------------------------------------------- video audit

def ffprobe(path):
    probe = shutil.which("ffprobe")
    if not probe:
        raise RuntimeError("ffprobe not found; video audit needs ffmpeg")
    out = subprocess.run(
        [probe, "-v", "error", "-show_streams", "-show_format",
         "-of", "json", path], capture_output=True, text=True).stdout
    return json.loads(out or "{}")


def audit_video(path):
    r = Report("video", path)
    info = ffprobe(path)
    streams = info.get("streams", [])
    vids = [s for s in streams if s.get("codec_type") == "video"]
    auds = [s for s in streams if s.get("codec_type") == "audio"]
    subs = [s for s in streams if s.get("codec_type") == "subtitle"]
    dur = float(info.get("format", {}).get("duration", 0) or 0)
    if not vids:
        r.metrics["note"] = "no video stream"
        return r
    v = vids[0]
    w0, h0 = int(v.get("width", 0)), int(v.get("height", 0))
    r.metrics = {"duration_s": round(dur, 1), "size": f"{w0}x{h0}",
                 "audio_streams": len(auds), "subtitle_streams": len(subs)}
    if min(w0, h0) and min(w0, h0) < 720:
        r.add("low_res", 8, evidence=f"{w0}x{h0}")
    if not auds:
        r.add("no_audio", 12)

    # sample frames ~1fps, cap 120 frames
    fps = 1.0 if dur <= 120 else 120.0 / max(dur, 1)
    frames = []
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            [_ffmpeg(), "-v", "error", "-i", path,
             "-vf", f"fps={fps:.4f},scale=270:-2",
             os.path.join(td, "f%04d.ppm")],
            capture_output=True)
        for name in sorted(os.listdir(td)):
            with open(os.path.join(td, name), "rb") as fh:
                frames.append(parse_ppm(fh.read()))
    r.metrics["frames_sampled"] = len(frames)
    if len(frames) < 2:
        return r

    lums = [luminance(px) for _, _, px in frames]
    means = [statistics.mean(l) for l in lums]
    black = sum(1 for m in means if m < 0.02) / len(means)
    flash = sum(1 for m in means if m > 0.97) / len(means)
    r.metrics["black_frame_share"] = round(black, 3)
    if black > 0.08:
        r.add("black_frames", min(16, black * 60),
              evidence=f"{black:.0%} sampled frames near-black")
    if flash > 0.03:
        r.add("flash_frames", 8, evidence=f"{flash:.0%} near-white frames")

    diffs = []
    for a, b in zip(lums, lums[1:]):
        step = max(1, len(a) // 4000)
        diffs.append(statistics.mean(
            abs(a[i] - b[i]) for i in range(0, len(a), step)))
    static = sum(1 for d in diffs if d < 0.004) / max(len(diffs), 1)
    longest = run = 0
    for d in diffs:
        run = run + 1 if d < 0.004 else 0
        longest = max(longest, run)
    r.metrics["static_share"] = round(static, 3)
    r.metrics["longest_static_s"] = round(longest / fps, 1)
    if static > 0.45 or longest / fps >= 6:
        r.add("static_video", min(20, 8 + static * 20),
              evidence=f"{static:.0%} near-identical frames, longest static {longest / fps:.0f}s")

    # letterbox: top+bottom rows near-black in most frames
    fw, fh = frames[0][0], frames[0][1]
    def row_mean(l, y):
        return statistics.mean(l[y * fw:(y + 1) * fw])
    lb = 0
    for l in lums:
        top = statistics.mean(row_mean(l, y) for y in range(max(1, fh // 12)))
        bot = statistics.mean(row_mean(l, y)
                              for y in range(fh - max(1, fh // 12), fh))
        mid = statistics.mean(row_mean(l, y)
                              for y in range(fh // 3, 2 * fh // 3))
        if top < 0.03 and bot < 0.03 and mid > 0.08:
            lb += 1
    if lb / len(lums) > 0.6:
        r.add("letterbox", 8, evidence=f"{lb}/{len(lums)} frames letterboxed")

    # burned-subtitle proxy: bottom-band edge activity that changes over time
    band = []
    for (fw_, fh_, px), l in zip(frames, lums):
        y0 = int(fh_ * 0.80)
        cnt = tot = 0
        for y in range(y0, fh_ - 1):
            for x in range(1, fw_ - 1):
                if abs(l[y * fw_ + x + 1] - l[y * fw_ + x - 1]) > 0.25:
                    cnt += 1
                tot += 1
        band.append(cnt / max(tot, 1))
    band_mean = statistics.mean(band)
    band_var = statistics.pstdev(band) if len(band) > 1 else 0
    r.metrics["subtitle_band_edge"] = round(band_mean, 3)
    if not subs and band_mean < 0.01:
        r.add("no_subtitle", 10,
              evidence="no subtitle stream, bottom band has no text-like activity",
              confidence="proxy")

    # audio silence
    if auds:
        out = subprocess.run(
            [_ffmpeg(), "-i", path, "-af", "silencedetect=noise=-45dB:d=2",
             "-f", "null", "-"], capture_output=True, text=True).stderr
        sil = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", out)]
        sil_share = sum(sil) / dur if dur else 0
        r.metrics["silence_share"] = round(min(sil_share, 1), 3)
        if sil_share > 0.5:
            r.add("no_audio", 10,
                  evidence=f"{sil_share:.0%} of duration near-silent")

    # representative frame visual audit (middle frame), scaled points x0.6
    mid = frames[len(frames) // 2]
    visual = audit_pixels(mid[0], mid[1], mid[2], path, "video-frame")
    for f in visual.findings:
        r.add(f["code"], f["points"] * 0.6, where="middle frame",
              evidence=f["evidence"], confidence=f["confidence"])
    return r


# ---------------------------------------------------------------- CLI

TEXT_EXT = {".txt", ".md", ".srt", ".vtt"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


def audit_path(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in TEXT_EXT:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return audit_text(fh.read(), path)
    if ext in IMAGE_EXT:
        return audit_image(path)
    if ext in VIDEO_EXT:
        return audit_video(path)
    raise SystemExit(f"unsupported file type: {path} "
                     f"(text {sorted(TEXT_EXT)}, image {sorted(IMAGE_EXT)}, "
                     f"video {sorted(VIDEO_EXT)})")


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="slop-audit",
        description="Audit a script, design, or video for AI-slop signals. "
                    "Heuristics only, not proof of AI generation.")
    ap.add_argument("files", nargs="+", help="script/design/video files, or - for stdin text")
    ap.add_argument("--json", action="store_true", help="JSON output")
    ap.add_argument("--lang", choices=["id", "en"], default="id")
    args = ap.parse_args(argv)

    reports = []
    for path in args.files:
        if path == "-":
            reports.append(audit_text(sys.stdin.read(), "<stdin>"))
        else:
            reports.append(audit_path(path))

    if args.json:
        print(json.dumps([r.to_dict(args.lang) for r in reports],
                         indent=2, ensure_ascii=False))
    else:
        for r in reports:
            print(r.render(args.lang))
            print()
    worst = max(r.score for r in reports)
    return 0 if worst < 30 else (1 if worst < 60 else 2)


if __name__ == "__main__":
    sys.exit(main())
