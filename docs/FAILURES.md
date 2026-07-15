# Failure modes and improvement plan

## 1. Hard-case intelligibility misses the target

No completed model/language pair reached the 10% overall corpus-WER target. The saved
transcripts show both ASR formatting variance and real synthesis errors:

- Kokoro English’s simple latency sentence is exact, but Whisper formats spoken flight
  identifiers as `B at 249`, `C 17`, and `2145`; the travel-domain corpus WER is 0.60.
- Kokoro Hindi’s finance output contains digit formatting plus real word errors such as
  `रुप्य` and `खाती`; overall WER is 0.3932.
- MMS Arabic changes healthcare words (`الدكتور`/drug pronunciation/`الطعام`) in addition
  to writing dosage numbers as digits; healthcare WER is 0.5556.
- MMS Hindi is the weakest fixed-voice route at 0.6453 overall WER; its technology case
  corrupts the brand/support/ticket phrase.
- XTTS English hallucinated an unrelated continuation in one latency trial: “it’s meant
  to be a good report and it’s you.” Its overall WER is 0.5797.
- XTTS Arabic and Hindi mix scripts or damage borrowed technical words/codes; overall WER
  is 0.3756 and 0.5470 respectively.
- Chatterbox English is exact on the simple case but reaches 0.4589 overall; finance,
  travel, and technology are 0.5882, 0.6222, and 0.5778. Chatterbox Arabic reaches 0.3615
  overall and 0.6444 on technology.

Improvement: add deterministic text normalization before TTS, expand numbers/codes using
language-specific rules, segment code-switched spans, add pronunciation lexicons for
names/brands, and fail closed when ASR verification exceeds a threshold. Fine-tuning or
LoRA should be evaluated on consented in-domain speech only after the normalization layer.

## 2. Cloning and CPU interactivity conflict

XTTS passes the 0.75 speaker-cosine target in all three languages (minimum retained score
0.8007 or higher), but its median RTF is 1.94–2.22 and ten-word batch latency is 10.06–
13.90 seconds. It is not an interactive CPU pipeline.

Chatterbox V3 is more current and permissively licensed, but MPS generation was terminated
by macOS on the 8-GB machine before a clip was produced. CPU generation completed in
English and Arabic, yet ten-word medians are 26.2421 and 40.9842 seconds and median RTFs
are 7.5501 and 7.3931. This is a hardware/deployment failure, not evidence that the model
is globally slow on a GPU.

The first Hindi CPU attempt failed to reach an end-of-sequence before process termination,
so it has no retained metric. A 300-token guard was then added, but retrying with only
2.0 GiB free would violate the 12 GiB heavy-model safety threshold. The retry was not
forced. `results/failures/chatterbox_hi.json` preserves the non-result explicitly.

Improvement: benchmark the same pinned weights on an NVIDIA GPU, precompute and cache
speaker conditionals, use streaming if the upstream model exposes a valid path, measure
concurrency and peak VRAM, and reject any deployment that does not pass p95 latency under
load. Keep Kokoro/MMS-class fixed voices as a fallback only where their license permits.

## 3. License blocks apparently attractive defaults

MMS is the fastest Arabic/Hindi baseline here but its CC-BY-NC-4.0 weights are not a
commercial-production default. XTTS’s CPML similarly limits the model and outputs to
non-commercial purposes. A fast benchmark does not override those terms.

Improvement: prefer MIT/Apache weight licenses, obtain a commercial license where needed,
and make license review a release gate alongside quality and latency.

## 4. Speaker score is indicative cross-language

Resemblyzer is an English-centric encoder. Arabic/Hindi similarity results are useful for
relative screening but are not a calibrated multilingual verification threshold. A high
cosine can also coexist with poor pronunciation.

Improvement: add a multilingual speaker-verification encoder, report genuine/impostor
score distributions, calibrate an operating threshold, and keep the human A/B result.

## 5. Human naturalness is not yet measured

MOS and same-speaker listener fields remain pending until real listeners complete the
blinded form. Objective metrics do not justify a “human-like” claim.

Improvement: collect at least three listeners per language, add confidence intervals and
pairwise preference, and recruit native Arabic/Hindi listeners for dialect and prosody
comments. The included local form makes this the only manual completion step.

## 6. Scope deliberately not claimed

This suite does not yet cover long paragraphs, dialogue interruption, noisy telephony,
dialects, emotion control, mixed-language sentences, concurrent requests, or GPU cost.
Those should be added before production. The five hard domains are a falsification set,
not a complete quality certification.
