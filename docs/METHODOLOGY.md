# Evaluation methodology

## Scope and assumptions

The assignment asks for the best human-like, fast open-source pipeline in English,
Modern Standard Arabic, and Hindi. “Best” is treated as a deployment decision rather than
a single leaderboard number: measured quality, latency, cloning support, model license,
and the available hardware all count. A model is called a winner only within the tested
matrix and named hardware; untested model-card claims are not converted into results.

Core speech generation is local and uses no paid or closed API. The reference clip is a
public-domain LJSpeech sample. The ASR and speaker encoders also run locally.

## Hardware and runtime

- Apple M2, 8 logical CPU cores, 8 GB unified memory
- macOS 26.5.1, arm64
- Python 3.11.14
- TTS timed on the device recorded in each raw row (`cpu` or `mps`)
- MLX Whisper is used only for ASR evaluation

Model load time is separated from inference. Each retained run loads a model once,
performs one discarded warm-up, then measures three trials per prompt. Timings use
`time.perf_counter()`. Audio writing and SHA-256 hashing occur after the timed region.

The completed matrix contains nine model/language pairs and 135 clips. Chatterbox Hindi
support remains in the configuration, but that attempted pair is excluded from aggregate
counts because no valid timing row or audio survived. Heavy-model runs require at least
12 GiB free disk on this 8-GB Mac to avoid swap exhaustion; the guard is tested.

## Test set

`data/test_cases.jsonl` contains five prompts per language:

1. a roughly ten-word latency sentence;
2. finance with amounts and account digits;
3. healthcare with a clinician name and dosage;
4. travel with a flight/ticket code and time;
5. technology with a product name and alphanumeric verification code.

The finance, healthcare, travel, and technology prompts are intentionally adversarial.
They test the names, numbers, borrowed words, and letter-digit codes that frequently fail
in real voice agents. That makes the overall WER harder than the ten-word case.

## Metrics and target rules

| Metric | Implementation | Pass rule |
|---|---|---|
| Human MOS | Blinded 1–5 listener form | mean at least 4.0 |
| Speaker similarity | Resemblyzer cosine on reference/generated utterance | minimum retained score at least 0.75 |
| Latency | median on the ten-word case | streaming first chunk under 0.5 s, or batch full clip under 2.0 s |
| RTF | median generation time / audio duration across all 15 clips | under 0.5 |
| Round-trip WER | MLX Whisper large-v3-turbo-q4, corpus WER | under 0.10 |

Kokoro exposes chunk iteration; its first yielded sentence chunk is timed as first audio.
The other adapters are measured as batch systems and never receive a fabricated streaming
number. Chatterbox and XTTS use the same reference clip for a controlled cloning test.

WER uses Unicode normalization, punctuation removal, lowercasing where applicable, and
whitespace normalization. It does **not** rewrite digits into spoken words after ASR.
Whisper often writes “forty two” as `42`; accepting a post-hoc rewrite would make the
score look better but would obscure both formatting variance and genuine pronunciation
errors. Per-domain rows and transcripts allow that effect to be inspected directly.

## Human evaluation protocol

Run `human_eval/prepare.py`, then `human_eval/serve.py`. The browser omits model names,
randomizes each language’s samples, requires a MOS score, and adds same-speaker A/B for
cloned samples. At least three listeners who understand a language should use headphones.
Until real ratings exist, MOS fields remain blank and their target status is `pending`.
No synthetic or AI-generated “human” ratings are inserted.

## Evidence layout

- `results/raw/*.jsonl`: timing, revision, license, device, checksum, and prompt per trial
- `results/evaluations/asr.jsonl`: transcript and per-clip WER
- `results/evaluations/speaker.jsonl`: per-clip cosine similarity
- `results/summary.csv`: model/language aggregates and target status
- `results/by_domain.csv`: difficult-domain breakdown
- `results/clip_manifest.csv`: one-to-one mapping of every retained WAV to provenance
- `outputs/audio/`: the 135 real PCM-16 WAV files
- `results/failures/`: machine-readable attempted runs with no valid retained measurement
- `docs/images/*.svg`: charts regenerated directly from `results/summary.csv`
- `docs/images/human-eval-ui.jpg`: screenshot of the real blinded listener workflow
- `configs/recommendations.yaml`: evidence-linked route choices and blocked promotion gates

All checkpoints are pinned by Hub revision or checkpoint digest. Raw files are evidence,
not hand-edited tables; `voice-summarize` regenerates the aggregate CSV/JSON artifacts.
