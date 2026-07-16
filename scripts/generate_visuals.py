from __future__ import annotations

import argparse
import csv
import html
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs" / "images"
LANGUAGE_COLORS = {"en": "#2563eb", "ar": "#ea580c", "hi": "#16a34a"}
MODEL_LABELS = {
    "chatterbox": "Chatterbox V3",
    "kokoro": "Kokoro-82M",
    "mms": "MMS-TTS",
    "xtts": "XTTS-v2",
}


def load_rows() -> list[dict[str, str]]:
    with (ROOT / "results" / "summary.csv").open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def svg_shell(title: str, description: str, width: int, height: int, body: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">{esc(title)}</title>
  <desc id="desc">{esc(description)}</desc>
  <style>
    .title {{ fill: #0f172a; font: 700 22px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    .subtitle {{ fill: #475569; font: 400 13px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    .label {{ fill: #1e293b; font: 500 12px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    .value {{ fill: #334155; font: 500 12px ui-monospace, SFMono-Regular, Menlo, monospace; }}
    .tick {{ fill: #64748b; font: 400 11px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    .grid {{ stroke: #cbd5e1; stroke-width: 1; }}
    .target {{ stroke: #dc2626; stroke-width: 2; stroke-dasharray: 6 5; }}
  </style>
  <rect width="{width}" height="{height}" fill="#ffffff"/>
{body}
</svg>
'''


def legend(y: int) -> str:
    parts = []
    x = 330
    for code, name in (("en", "English"), ("ar", "Arabic"), ("hi", "Hindi")):
        parts.append(f'  <rect x="{x}" y="{y - 10}" width="11" height="11" rx="2" fill="{LANGUAGE_COLORS[code]}"/>')
        parts.append(f'  <text class="tick" x="{x + 17}" y="{y}">{name}</text>')
        x += 95
    return "\n".join(parts)


def horizontal_bar_chart(
    *,
    filename: str,
    title: str,
    subtitle: str,
    rows: list[dict[str, str]],
    value_key: str,
    maximum: float,
    target: float,
    target_label: str,
    formatter,
    minimum: float = 0.0,
) -> str:
    width = 980
    left = 180
    right = 100
    plot_width = width - left - right
    top = 116
    row_height = 36
    height = top + len(rows) * row_height + 62
    plot_bottom = top + len(rows) * row_height

    def x_position(value: float) -> float:
        return left + (value - minimum) / (maximum - minimum) * plot_width

    body = [
        f'  <text class="title" x="24" y="34">{esc(title)}</text>',
        f'  <text class="subtitle" x="24" y="57">{esc(subtitle)}</text>',
        legend(78),
    ]
    ticks = 5
    for index in range(ticks + 1):
        value = minimum + (maximum - minimum) * index / ticks
        x = x_position(value)
        body.append(f'  <line class="grid" x1="{x:.1f}" y1="{top - 10}" x2="{x:.1f}" y2="{plot_bottom}"/>')
        body.append(f'  <text class="tick" x="{x:.1f}" y="{plot_bottom + 20}" text-anchor="middle">{formatter(value)}</text>')

    target_x = x_position(target)
    body.append(f'  <line class="target" x1="{target_x:.1f}" y1="{top - 16}" x2="{target_x:.1f}" y2="{plot_bottom}"/>')
    body.append(f'  <text class="tick" x="{target_x + 5:.1f}" y="{top - 21}">{esc(target_label)}</text>')

    for index, row in enumerate(rows):
        value = float(row[value_key])
        y = top + index * row_height
        label = f'{MODEL_LABELS[row["model"]]} / {row["language"].upper()}'
        start_x = x_position(minimum)
        end_x = x_position(value)
        body.append(f'  <text class="label" x="{left - 12}" y="{y + 14}" text-anchor="end">{esc(label)}</text>')
        body.append(
            f'  <rect x="{start_x:.1f}" y="{y}" width="{max(end_x - start_x, 2):.1f}" height="20" rx="4" fill="{LANGUAGE_COLORS[row["language"]]}"/>'
        )
        body.append(f'  <text class="value" x="{min(end_x + 8, width - 68):.1f}" y="{y + 14}">{formatter(value)}</text>')

    svg = svg_shell(title, subtitle, width, height, "\n".join(body))
    write_or_check(OUTPUT_DIR / filename, svg)
    return svg


def latency_chart(rows: list[dict[str, str]]) -> str:
    width = 980
    left = 180
    right = 130
    plot_width = width - left - right
    top = 116
    row_height = 36
    height = top + len(rows) * row_height + 62
    plot_bottom = top + len(rows) * row_height
    minimum = 0.25
    maximum = 32.0

    def x_position(value: float) -> float:
        return left + (math.log2(value) - math.log2(minimum)) / (
            math.log2(maximum) - math.log2(minimum)
        ) * plot_width

    body = [
        '  <text class="title" x="24" y="34">Ten-word latency vs target</text>',
        '  <text class="subtitle" x="24" y="57">Ratio to the applicable target; left of 1× passes. Labels show measured seconds.</text>',
        legend(78),
    ]
    for value in (0.25, 0.5, 1, 2, 4, 8, 16, 32):
        x = x_position(value)
        body.append(f'  <line class="grid" x1="{x:.1f}" y1="{top - 10}" x2="{x:.1f}" y2="{plot_bottom}"/>')
        body.append(f'  <text class="tick" x="{x:.1f}" y="{plot_bottom + 20}" text-anchor="middle">{value:g}×</text>')
    target_x = x_position(1.0)
    body.append(f'  <line class="target" x1="{target_x:.1f}" y1="{top - 16}" x2="{target_x:.1f}" y2="{plot_bottom}"/>')
    body.append(f'  <text class="tick" x="{target_x + 5:.1f}" y="{top - 21}">target</text>')

    for index, row in enumerate(rows):
        mode = row["delivery_mode"]
        measured = float(
            row["latency_case_first_audio_median_s"]
            if mode == "streaming_chunks"
            else row["latency_case_full_clip_median_s"]
        )
        threshold = 0.5 if mode == "streaming_chunks" else 2.0
        ratio = measured / threshold
        y = top + index * row_height + 10
        x = x_position(ratio)
        label = f'{MODEL_LABELS[row["model"]]} / {row["language"].upper()}'
        body.append(f'  <text class="label" x="{left - 12}" y="{y + 4}" text-anchor="end">{esc(label)}</text>')
        body.append(f'  <line x1="{left}" y1="{y}" x2="{x:.1f}" y2="{y}" stroke="{LANGUAGE_COLORS[row["language"]]}" stroke-width="4" stroke-linecap="round"/>')
        body.append(f'  <circle cx="{x:.1f}" cy="{y}" r="7" fill="{LANGUAGE_COLORS[row["language"]]}" stroke="#ffffff" stroke-width="2"/>')
        body.append(f'  <text class="value" x="{min(x + 12, width - 116):.1f}" y="{y + 4}">{measured:.3f}s</text>')

    svg = svg_shell(
        "Ten-word latency versus target",
        "Each model-language pair plotted as a ratio to its applicable streaming or batch latency target.",
        width,
        height,
        "\n".join(body),
    )
    write_or_check(OUTPUT_DIR / "latency-comparison.svg", svg)
    return svg


def hero_svg() -> str:
    body = '''  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#0f172a"/><stop offset="1" stop-color="#1d4ed8"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="360" rx="24" fill="url(#bg)"/>
  <circle cx="1080" cy="52" r="150" fill="#60a5fa" opacity="0.16"/>
  <circle cx="1110" cy="330" r="210" fill="#22d3ee" opacity="0.10"/>
  <text x="64" y="104" fill="#bfdbfe" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="22" font-weight="600" letter-spacing="2">OPEN-SOURCE VOICE AI</text>
  <text x="64" y="162" fill="#ffffff" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="46" font-weight="700">Multilingual Benchmark Platform</text>
  <text x="64" y="204" fill="#dbeafe" font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="22">English · Modern Standard Arabic · Hindi</text>
  <g font-family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif">
    <rect x="64" y="246" width="202" height="72" rx="14" fill="#ffffff" opacity="0.12"/>
    <text x="84" y="277" fill="#ffffff" font-size="26" font-weight="700">135</text><text x="84" y="301" fill="#dbeafe" font-size="15">generated WAV clips</text>
    <rect x="286" y="246" width="202" height="72" rx="14" fill="#ffffff" opacity="0.12"/>
    <text x="306" y="277" fill="#ffffff" font-size="26" font-weight="700">135</text><text x="306" y="301" fill="#dbeafe" font-size="15">ASR evaluations</text>
    <rect x="508" y="246" width="202" height="72" rx="14" fill="#ffffff" opacity="0.12"/>
    <text x="528" y="277" fill="#ffffff" font-size="26" font-weight="700">75</text><text x="528" y="301" fill="#dbeafe" font-size="15">speaker comparisons</text>
    <rect x="730" y="246" width="202" height="72" rx="14" fill="#ffffff" opacity="0.12"/>
    <text x="750" y="277" fill="#ffffff" font-size="26" font-weight="700">9</text><text x="750" y="301" fill="#dbeafe" font-size="15">model-language pairs</text>
  </g>'''
    return svg_shell(
        "Multilingual Voice AI Benchmark Platform",
        "Evidence-backed open-source TTS evaluation for English, Arabic, and Hindi with 135 clips.",
        1200,
        360,
        body,
    )


CHECK = False


def write_or_check(path: Path, content: str) -> None:
    if CHECK:
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            raise SystemExit(f"Visual is stale; regenerate it: {path.relative_to(ROOT)}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"Wrote {path.relative_to(ROOT)}")


def main() -> None:
    global CHECK
    parser = argparse.ArgumentParser(description="Generate benchmark SVGs from summary.csv")
    parser.add_argument("--check", action="store_true", help="Fail if committed SVGs are stale")
    args = parser.parse_args()
    CHECK = args.check
    rows = load_rows()

    write_or_check(OUTPUT_DIR / "benchmark-hero.svg", hero_svg())
    horizontal_bar_chart(
        filename="wer-comparison.svg",
        title="Round-trip corpus WER",
        subtitle="Lower is better. The red line is the 0.10 acceptance target.",
        rows=rows,
        value_key="round_trip_corpus_wer",
        maximum=0.70,
        target=0.10,
        target_label="target 0.10",
        formatter=lambda value: f"{value:.2f}",
    )
    latency_chart(rows)
    horizontal_bar_chart(
        filename="rtf-comparison.svg",
        title="Real-time factor",
        subtitle="Lower is better. Values below 1× generate faster than playback; target is 0.50.",
        rows=rows,
        value_key="rtf_median",
        maximum=8.0,
        target=0.50,
        target_label="target 0.50",
        formatter=lambda value: f"{value:.2f}",
    )
    speaker_rows = [row for row in rows if row["speaker_cosine_min"]]
    horizontal_bar_chart(
        filename="speaker-similarity.svg",
        title="Minimum speaker cosine similarity",
        subtitle="Cloning candidates only. Higher is better; minimum retained score shown.",
        rows=speaker_rows,
        value_key="speaker_cosine_min",
        minimum=0.70,
        maximum=1.00,
        target=0.75,
        target_label="target 0.75",
        formatter=lambda value: f"{value:.2f}",
    )
    if CHECK:
        print("Benchmark visuals are current.")


if __name__ == "__main__":
    main()
