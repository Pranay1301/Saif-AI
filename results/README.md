# Results data dictionary

- `raw/*.jsonl`: one generation row per retained clip. Includes hardware, model load time,
  inference-only latency, duration, RTF, revision, license, path, and SHA-256.
- `evaluations/asr.jsonl`: MLX Whisper transcripts, normalization, WER, and evaluator pin.
- `evaluations/speaker.jsonl`: Resemblyzer cosine similarity for cloning candidates.
- `summary.csv` / `summary.json`: aggregate metric values plus explicit pass/fail/pending.
- `by_domain.csv`: three-trial median timing and corpus WER by domain.
- `clip_manifest.csv`: compact clip-to-model/config/text map for listening and audit.
- `human/ratings.jsonl`: created only when real listeners submit the blinded form.
- `failures/*.json`: attempted model/language runs that produced no valid retained metric.

`successful_trials` should equal 15 for each completed model/language pair. Blank MOS is
intentional and means no human ratings were supplied; it is not zero and is not a pass.
The Chatterbox Hindi failure record is also intentional; its absence from `summary.csv`
means “not measured,” not a hidden failure score.
