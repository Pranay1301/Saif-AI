# Multilingual Open-Source Voice Benchmark

This repository is the Code-track submission for the Infinia/Saif AI Engineer (Voice)
case study. It contains runnable English, Modern Standard Arabic, and Hindi TTS pipelines;
real generated clips; repeated latency/RTF benchmarks; round-trip ASR WER; cross-language
speaker-embedding similarity for the cloning model; and a blinded human MOS/A-B workflow.

Start with [SUBMISSION.md](SUBMISSION.md) for the decision, measured results, limitations,
and one-paragraph executive summary. Raw, append-only measurements live under
[`results/`](results/), and every retained clip is mapped to a model revision and test case.

## Benchmark matrix

| Language | Models actually run | Cloning |
|---|---|---|
| English | Chatterbox Multilingual V3, Kokoro-82M, XTTS-v2 | Chatterbox, XTTS-v2 |
| Arabic | Chatterbox Multilingual V3, MMS-TTS Arabic, XTTS-v2 | Chatterbox, XTTS-v2 |
| Hindi | Kokoro-82M, MMS-TTS Hindi, XTTS-v2 | XTTS-v2 |

Chatterbox V3 declares Hindi support, but the local Hindi attempt produced no retained
clip before termination and the safe retry was blocked by the resource guard. It is
recorded as an attempted candidate—not a completed benchmark—in
[`results/failures/chatterbox_hi.json`](results/failures/chatterbox_hi.json).

The suite covers five domains per language: latency, finance, healthcare, travel, and
technology. Hard cases include names, drug terminology, spoken account/flight/ticket
codes, and times. Numbers and codes are written as intended to be spoken so WER measures
acoustic intelligibility rather than an arbitrary text-normalization convention.

## Reproduce on Apple silicon

Prerequisites: macOS on Apple silicon, Python 3.11, `uv`, `ffmpeg`, and at least 12 GiB
free before starting Chatterbox or XTTS. The recorded run used an 8-GB Apple M2. MLX is
used only for the ASR evaluator. The benchmark refuses a heavyweight model below that
disk threshold because swap growth can crash an 8-GB Mac.

```bash
uv sync --extra apple-asr --extra dev
export HF_HOME="$PWD/.cache/huggingface"
export TTS_HOME="$PWD/.cache/tts"
```

Chatterbox’s current pinned source constrains Torch/Transformers differently from the
base evaluator environment. Install it separately so reproducing it does not silently
downgrade the other pipelines:

```bash
uv venv .venv-chatterbox --python 3.11
uv pip install --python .venv-chatterbox/bin/python -r requirements-chatterbox.txt
uv pip install --python .venv-chatterbox/bin/python --no-deps -e .
export HOME="$PWD/.cache/chatterbox-home"
export HF_HOME="$PWD/.cache/huggingface"
```

XTTS-v2 is under the Coqui Public Model License. Review it before explicitly accepting
its terms for the download/run:

```bash
export COQUI_TOS_AGREED=1
```

Run the complete benchmark matrix with three measured trials after one warm-up:

```bash
uv run voice-benchmark --model kokoro --language en --trials 3 --warmups 1
uv run voice-benchmark --model kokoro --language hi --trials 3 --warmups 1
uv run voice-benchmark --model mms --language ar --trials 3 --warmups 1
uv run voice-benchmark --model mms --language hi --trials 3 --warmups 1
uv run voice-benchmark --model xtts --language en --trials 3 --warmups 1
uv run voice-benchmark --model xtts --language ar --trials 3 --warmups 1
uv run voice-benchmark --model xtts --language hi --trials 3 --warmups 1

.venv-chatterbox/bin/voice-benchmark --model chatterbox --language en --device cpu --trials 3 --warmups 1
.venv-chatterbox/bin/voice-benchmark --model chatterbox --language ar --device cpu --trials 3 --warmups 1
```

Hindi Chatterbox was attempted but has no retained measurement. Reproduce that candidate
only on an adequately provisioned machine; do not use `--allow-low-disk` on this 8-GB Mac.

Evaluate and aggregate:

```bash
uv run voice-evaluate all
uv run voice-summarize
```

Each model is loaded once per command. Warm-up output is discarded; measured trial audio
is retained. `model_load_s` is recorded separately. `first_audio_s` is populated only when
the adapter exposes chunks (Kokoro); batch systems report full-clip latency, never a fake
streaming number.

## Human MOS and same-speaker A/B

Automated metrics cannot replace listeners. Create the blinded manifest after generation,
then ask at least three people who understand each language to rate with headphones:

```bash
uv run python human_eval/prepare.py
uv run python human_eval/serve.py
```

Open `http://127.0.0.1:8765`. Ratings are written to
`results/human/ratings.jsonl`; rerun `voice-summarize` afterward. Model names are hidden in
the browser, samples are randomized, and Chatterbox/XTTS samples include the public-domain
reference for a same-speaker A/B judgment. Do not submit a human MOS row until real
listeners have completed it.

## Tests

```bash
uv run pytest
uv run ruff check src tests human_eval scripts
uv run python scripts/verify_submission.py
```

## Repository map

```text
configs/models.yaml          pinned model IDs, revisions, voices, and licenses
data/test_cases.jsonl        15 multilingual, multi-domain evaluation prompts
src/voicebench/models/       isolated lazy-loading TTS adapters
src/voicebench/benchmark.py  repeated warm timing and audio evidence
src/voicebench/evaluate.py   MLX Whisper WER and Resemblyzer cosine similarity
src/voicebench/summarize.py  aggregate and per-domain tables
human_eval/                  blinded human MOS/A-B application
outputs/audio/               actual generated WAV clips
results/raw/                 per-trial timings and provenance
results/evaluations/         ASR transcripts/WER and speaker similarity
```

## Licenses and disclosure

- Kokoro-82M weights: Apache-2.0.
- Meta MMS-TTS checkpoints: CC-BY-NC-4.0; suitable for this non-commercial case study,
  but not the production recommendation if commercial use is required.
- XTTS-v2 weights: Coqui Public Model License.
- Chatterbox code and weights: MIT; generated audio includes its built-in PerTh watermark.
- Whisper/MLX evaluator and Resemblyzer: open-source; they are evaluation tools, not core
  speech generation.
- LJSpeech cloning reference: public domain; provenance and checksum are documented in
  [`assets/references/README.md`](assets/references/README.md).
- No closed speech-generation API was used. AI assistance was used for engineering and
  documentation; all reported inference results come from saved local runs.
