# Submission: Multilingual Voice AI Pipeline

> **Executive summary.** On the measured Apple M2 CPU, my evidence-based language router
> uses Kokoro-82M for English and Hindi fixed voices and MMS-TTS for an Arabic
> non-commercial prototype: Kokoro delivered median RTF 0.1727/0.1687 and MMS Arabic
> delivered RTF 0.1253 with a 0.8878 s ten-word batch latency. These are the fastest
> intelligible options in the tested matrix, but none is yet a production-quality winner:
> every completed pair missed the 10% hard-corpus WER bar and real-listener MOS is
> deliberately pending. For commercial Arabic or cloning, Chatterbox Multilingual V3 is
> the preferred *candidate* because it is MIT-licensed and passed the speaker-screening
> threshold (Arabic minimum cosine 0.8787; English 0.9043), but it must be re-benchmarked
> on an NVIDIA GPU: CPU ten-word latency was 40.9842 s in Arabic and 26.2421 s in English.
> XTTS also passed speaker similarity but was slow and non-commercially licensed. A Hindi
> Chatterbox attempt produced no valid clip before termination and was not retried with
> only 2 GiB disk free, so no Hindi Chatterbox number is invented. The honest conclusion
> is a fast fixed-voice router today, with Chatterbox gated behind GPU, WER, and human MOS
> validation rather than an unsupported claim that one model clears every target.

## Decision

| Language | Best tested route on this hardware | Why it won | Production qualification |
|---|---|---|---|
| English | **Kokoro-82M (`af_heart`)** | Permissive Apache-2.0; RTF 0.1727; exact ASR on the simple latency case; far faster than the two cloning models | First chunk 0.6983 s misses 0.5 s; hard-corpus WER 0.4203; MOS required |
| Arabic (MSA) | **MMS-TTS Arabic** for evaluation/prototype | Fastest tested Arabic route; RTF 0.1253 and 0.8878 s ten-word batch latency; best Arabic corpus WER at 0.3192 | CC-BY-NC-4.0 blocks a commercial default. For commercial/cloning, test MIT Chatterbox on GPU; no tested Arabic route clears quality |
| Hindi | **Kokoro-82M (`hf_alpha`)** | Apache-2.0; RTF 0.1687; lowest tested Hindi corpus WER at 0.3932 | First chunk 0.8398 s and WER miss targets; fixed voice only. No cloning candidate is approved |

“Winner” means best among the models actually completed on the named machine. It does not
mean globally best or ready to ship. Naturalness cannot be ranked conclusively until the
included blinded study has real Hindi-, Arabic-, and English-speaking listeners.

## Measured results

All values below are regenerated from the retained raw rows. Latency is the median on the
roughly ten-word case. `first` is time to the adapter's first yielded audio chunk; `batch`
is full-clip time. Speaker is the **minimum** cosine across 15 samples, making its pass
rule stricter than using only the mean. Targets are MOS at least 4.0, speaker cosine at
least 0.75, first chunk under 0.5 s or batch under 2.0 s, RTF under 0.5, and corpus WER
under 0.10.

| Model | Lang | MOS | Speaker min | 10-word latency | Median RTF | Hard-corpus WER |
|---|---:|---:|---:|---:|---:|---:|
| Chatterbox V3 | ar | pending | **0.8787 pass** | 40.9842 s batch, fail | 7.3931 fail | 0.3615 fail |
| Chatterbox V3 | en | pending | **0.9043 pass** | 26.2421 s batch, fail | 7.5501 fail | 0.4589 fail |
| Kokoro-82M | en | pending | n/a, fixed voice | 0.6983 s first, fail | **0.1727 pass** | 0.4203 fail |
| Kokoro-82M | hi | pending | n/a, fixed voice | 0.8398 s first, fail | **0.1687 pass** | 0.3932 fail |
| MMS-TTS | ar | pending | n/a, fixed voice | **0.8878 s batch, pass** | **0.1253 pass** | 0.3192 fail |
| MMS-TTS | hi | pending | n/a, fixed voice | **0.5711 s batch, pass** | **0.1257 pass** | 0.6453 fail |
| XTTS-v2 | ar | pending | **0.8026 pass** | 10.0604 s batch, fail | 2.2102 fail | 0.3756 fail |
| XTTS-v2 | en | pending | **0.8042 pass** | 13.9000 s batch, fail | 1.9386 fail | 0.5797 fail |
| XTTS-v2 | hi | pending | **0.8007 pass** | 13.0045 s batch, fail | 2.2214 fail | 0.5470 fail |

The full timing p95s, means, target fields, and per-domain results are in
[`results/summary.csv`](results/summary.csv), [`results/summary.json`](results/summary.json),
and [`results/by_domain.csv`](results/by_domain.csv). Evidence totals:

- 9 completed model/language pairs;
- 5 domains per pair and 3 retained trials per domain;
- 135 real PCM-16 WAV files and 135 checksum-matched generation rows;
- 135 local ASR transcripts; and
- 75 similarity rows for the five completed cloning pairs.

## What the numbers mean

### Naturalness and human A/B

MOS is **not reported** because the required real listeners have not yet submitted the
blinded form. The field is blank/`pending`, not zero and not a pass. Automated WER or
speaker embeddings are not substituted for a human opinion. `human_eval/manifest.json`
contains 45 blinded trial-1 samples; `human_eval/serve.py` collects MOS and same-speaker
judgments without exposing model names. This is the one manual step remaining before the
submission can honestly claim a MOS result.

### Intelligibility

The ten-word case sometimes looks good—Chatterbox and Kokoro English are exact, and XTTS
Arabic is 0.0333—but no model stays below 0.10 across finance, healthcare, travel, and
technology. The hard prompts deliberately include drug names, names, spoken digits,
flight/ticket codes, times, and borrowed technical terms. The WER calculation does not
post-process ASR digits back into words, so it exposes formatting variation as well as
real pronunciation failures. Saved per-clip transcripts make both inspectable.

The strongest completed corpus WER per language is:

- English: Kokoro 0.4203;
- Arabic: MMS-TTS 0.3192; and
- Hindi: Kokoro 0.3932.

Those values are not softened to make the target appear met.

### Cloning

Chatterbox and XTTS use the same 9.655 s public-domain LJSpeech reference. Both pass the
0.75 Resemblyzer minimum-cosine screen where completed. Chatterbox scores higher, but
Resemblyzer is English-centric and a high embedding cosine can coexist with damaged
words. Therefore cross-language scores are screening evidence, not identity
certification; the human A/B result remains required.

### Speed

MMS and Kokoro are comfortably faster than real time on CPU. Chatterbox and XTTS are not
interactive on this machine. Chatterbox's retained CPU full-clip medians are 58.3885 s
for Arabic and 43.0600 s for English. An MPS English attempt was terminated before a clip
was produced on 8 GB unified memory, so GPU performance is not inferred from CPU data.

## Pipelines built

The shared adapter interface exposes four local open-source generators:

1. **Kokoro pipeline** — pinned Kokoro-82M weights, `af_heart` English or `hf_alpha`
   Hindi voice, speed 1.0, chunk iterator retained for first-audio timing.
2. **MMS pipeline** — pinned language-specific VITS checkpoint, deterministic batch
   inference for Arabic or Hindi.
3. **XTTS pipeline** — XTTS-v2 with sentence splitting disabled and a public-domain
   reference clip; the downloaded checkpoint is identified by SHA-256.
4. **Chatterbox pipeline** — pinned Multilingual V3 weights and upstream code commit,
   precomputed reference conditionals, default sampling values recorded in YAML, and a
   300-token safety cap. Completed for English and Arabic only.

For a production voice agent I would add language-aware text normalization before TTS,
route fixed/cloned voice requirements explicitly, stream only from adapters with genuine
incremental output, and run ASR verification on names/codes before delivery. A commercial
route must also reject non-commercial weights at configuration load time.

The proposed serving boundary, versioned model-policy lifecycle, canary/rollback plan,
observability, drift detection, privacy controls, and honest GPU cost worksheet are in
[`docs/PRODUCTION.md`](docs/PRODUCTION.md). The current blocked promotion state is encoded
in [`configs/recommendations.yaml`](configs/recommendations.yaml).

## Reproducibility and provenance

Recorded hardware and runtime:

- Apple M2, 8 logical CPU cores, 8 GB unified memory;
- macOS 26.5.1 arm64 and Python 3.11.14;
- one discarded warm-up followed by three measured trials per prompt; and
- model load time separated from inference time.

Pinned generation sources:

| Component | Immutable identifier | License/use |
|---|---|---|
| Kokoro-82M | `f3ff3571791e39611d31c381e3a41a3af07b4987` | Apache-2.0 |
| MMS Arabic | `afba26a4b470f9ae64aeeea91b99f080dee410de` | CC-BY-NC-4.0 |
| MMS Hindi | `1d83b223ec78e30b944f7d96bd117eb3d7023303` | CC-BY-NC-4.0 |
| XTTS-v2 | checkpoint SHA-256 `c7ea20001c6a0a841c77e252d8409f6a74fb423e79b3206a0771ba5989776187` | Coqui Public Model License |
| Chatterbox V3 weights | `5bb1f6ee58e50c3b8d408bc82a6d3740c2db6e18` | MIT |
| Chatterbox source | `65b18437192794391a0308a8f705b1e33e633948` | MIT |
| MLX Whisper evaluator | `660c343bbf4e52ac257f0b7d952e5388e6f93bef` | MIT |
| Resemblyzer | package 0.1.4 | Apache-2.0 |

The reference WAV's upstream commit and checksum are in
[`assets/references/README.md`](assets/references/README.md). No closed API was used for
generation or evaluation. AI coding assistance was used and is disclosed; all reported
audio and metrics are saved local outputs rather than model-card claims.

## Failure modes and next experiments

1. **Hard inputs fail:** all corpus WER values miss 10%. Add number/code expansion,
   pronunciation lexicons, code-switch segmentation, and ASR rejection before fine-tuning.
2. **Cloning is too slow on CPU:** rerun pinned Chatterbox and XTTS on an NVIDIA GPU,
   report first chunk, p50/p95 under concurrency, peak VRAM, and cost per audio minute.
3. **Hindi Chatterbox did not yield evidence:** the first general-V3 CPU attempt did not
   terminate cleanly; the safe retry was blocked at 2.0 GiB free vs the 12 GiB guard.
   Repeat on a larger GPU host. The exact non-result is preserved in
   [`results/failures/chatterbox_hi.json`](results/failures/chatterbox_hi.json).
4. **Licenses narrow the router:** MMS and XTTS are evaluation baselines, not commercial
   defaults. Retest Apache/MIT alternatives before launch.
5. **MOS is pending:** collect at least three proficient listeners per language, report
   confidence intervals and same-speaker preference, then regenerate the summary.
6. **Coverage remains finite:** add long-form speech, mixed-language text, dialectal
   Arabic, more Indic languages, emotion, interruptions, telephony noise, and concurrency.

More transcript examples and the improvement plan are in
[`docs/FAILURES.md`](docs/FAILURES.md). Setup and exact commands are in
[`README.md`](README.md).
