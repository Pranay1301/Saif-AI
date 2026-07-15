# Generated audio

Every retained file under `audio/<model>/<language>/` is real PCM-16 output from the
corresponding adapter. Filenames follow `<case_id>_trial<trial>.wav`.

`results/clip_manifest.csv` is the authoritative map from clip to:

- input text and domain;
- model and pinned revision;
- model license;
- trial number; and
- SHA-256 checksum.

Representative comparisons use trial 1 of each language’s `*_latency_10w`, finance,
healthcare, travel, and technology cases. Smoke outputs are excluded.
