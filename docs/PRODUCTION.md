# Production and LLMOps design

This document separates the **implemented offline benchmark** from a **proposed serving
system**. No serving throughput, GPU VRAM, availability, or cloud cost is claimed because
the retained run used an 8-GB Apple M2 CPU and did not measure production concurrency.

## Serving boundary

```mermaid
flowchart LR
    A["Authenticated request"] --> B["Language assertion / detection"]
    B --> C["Text normalization + PII policy"]
    C --> D["Versioned route policy"]
    D --> E["Fixed-voice worker"]
    D --> F["Cloning worker"]
    E --> G["Chunk / WAV response"]
    F --> G

    G --> H["Online telemetry"]
    H --> I["Latency / RTF / errors / saturation"]
    H --> J["Sampled ASR verification"]
    H --> K["Human quality queue"]

    L["Offline benchmark artifacts"] --> M["Promotion gates"]
    N["License + security review"] --> M
    O["GPU load test"] --> M
    K --> M
    M --> D
```

The benchmark CLI currently accepts an explicit language and model. Language detection,
the serving API, queues, authentication, and online monitoring are proposed components;
they are not disguised as implemented or measured features.

## Model registry and lineage

`configs/models.yaml` is the offline registry. Each retained generation row adds:

- model ID plus an immutable Hub/source revision or checkpoint SHA-256;
- model license and device;
- generation parameters and voice/reference identity;
- benchmark ID, hardware, test case, trial, and warm-up count;
- audio path plus SHA-256; and
- load time, delivery mode, latency, duration, and RTF.

`configs/recommendations.yaml` is a separate policy artifact. It points to evidence pairs,
declares permitted use, and records blockers. Its top-level state is
`not_production_approved`; changing that status should require a reviewed pull request and
all promotion gates below.

For a deployed registry, store the following as one immutable release record:

```text
release_id
model/checkpoint digest
adapter source commit
tokenizer/phonemizer revision
normalization-rules revision
voice/reference digest and consent record
container digest
hardware/runtime profile
offline evaluation artifact digest
license approval
route-policy revision
```

## Promotion gates

A candidate moves from research to shadow, canary, and production only when the same
artifact clears every applicable gate:

| Gate | Required evidence | Current state |
|---|---|---|
| Naturalness | MOS ≥ 4.0 with at least three proficient listeners per language | Pending |
| Intelligibility | Hard-corpus round-trip WER < 0.10 plus transcript review | Failed for all completed pairs |
| Latency | First chunk < 0.5 s or batch clip < 2.0 s on serving hardware | Mixed; selected English/Hindi routes fail |
| Throughput | p50/p95/p99 latency under expected concurrency, with saturation point | Not measured |
| Cloning | Minimum cosine ≥ 0.75 plus human same-speaker A/B | Automated screen passes where completed; human A/B pending |
| Reliability | Timeout, OOM, empty-audio, corrupt-output, and retry tests | Partial; heavy-model disk guard exists |
| License | Model, output, reference, dependency, and commercial-use review | MMS/XTTS block commercial default |
| Privacy/security | Consent, deletion, encryption, access control, abuse review | Design only |

No average score can override a failed legal, consent, or safety gate.

## Rollout and rollback

1. **Shadow:** mirror production text after redaction; generate without returning audio.
2. **Internal:** test named languages/domains with staff and consented references.
3. **Canary:** route 1–5% of eligible traffic to an immutable candidate release.
4. **A/B:** compare naturalness preference, task completion, replays, interruption rate,
   latency, errors, and cost against the current route.
5. **Promote:** increase exposure only while automated and human guardrails remain green.
6. **Rollback:** atomically restore the previous versioned route-policy document. Do not
   rebuild a container during an incident.

Rollback triggers should include p95 latency/SLO breach, OOM or empty-audio rate, WER
proxy degradation, listener complaints, wrong-language output, consent-policy violation,
or a newly discovered license issue.

## Observability

### Per-request telemetry

- release, route-policy, model, language, voice ID pseudonym, device, and worker version;
- queue time, model load/cache status, first-audio latency, full latency, duration, RTF;
- input character/token count and normalized-text rule version;
- streaming chunk count/gaps, retries, timeout, error type, and output checksum; and
- sampled ASR transcript metrics after PII redaction.

Do not log raw cloning audio or unrestricted text by default. Store a salted request hash,
redacted features, and short-lived encrypted debug payload only under an approved incident
workflow. Keep reference consent, purpose, retention, deletion, and access audit records.

### Service views and alerts

Dashboards should segment p50/p95/p99 by model, language, text-length bucket, domain,
route-policy revision, and hardware. Alert on:

- first-audio/full-latency and queue-time SLO burn;
- RTF regression, GPU/CPU memory saturation, and worker restarts;
- timeout, empty/corrupt audio, fallback, and wrong-language rates;
- sampled ASR WER/proxy shifts for numbers, names, codes, and code-switching; and
- model/reference/config digests that do not match the active release record.

## Drift detection

Compare a rolling production window with the release evaluation set for:

- language and domain mix;
- text length and punctuation;
- number, currency, time, name, acronym, and alphanumeric-code frequency;
- code-switching and script distribution;
- sampled ASR disagreement and repeated-play/abandonment signals; and
- MOS/A-B results from a recurring, consented listener panel.

Use population stability or Jensen–Shannon divergence for feature distributions, but
trigger review from practical impact rather than a single statistical threshold. Add new
failure clusters to the regression set before changing normalization or model weights.

## Capacity and cost measurement

The CPU benchmark cannot justify estimates such as “2 GB VRAM” or “$X per 1,000
requests.” Those values depend on GPU, precision, batching, concurrency, text/audio
length, autoscaling, and utilization. Measure them on the intended deployment shape.

Record for each candidate:

| Input | Unit |
|---|---|
| GPU type and on-demand/reserved price | currency/hour |
| Model precision and peak allocated/reserved memory | GB |
| Concurrent streams at the latency SLO | streams |
| Sustained successful throughput | requests/second |
| Generated audio throughput | audio minutes/hour |
| Idle and loaded power/utilization | percent or watts |

Then calculate:

```text
cost_per_1k_requests = hourly_instance_cost * 1000 / (requests_per_second * 3600)
cost_per_audio_minute = hourly_instance_cost / audio_minutes_generated_per_hour
```

Report p95 latency, failure rate, and utilization beside either cost. A low cost derived
from overload, batching delay, or failed requests is not a valid production result.

## Incident runbook

1. Freeze the active policy and capture release/config digests.
2. Compare queue, first-audio, RTF, error, and saturation changes by model/language.
3. Disable the affected route or cloning feature; fall back only to a license-approved
   release with a known quality envelope.
4. Roll back the policy pointer if the candidate is implicated.
5. Preserve redacted traces and audio hashes, not unrestricted customer content.
6. Reproduce on the pinned artifact, add a regression case, and require gates before
   re-promotion.

## Immediate next experiments

- Run pinned Chatterbox/XTTS on an NVIDIA GPU with concurrency and peak-VRAM capture.
- Add deterministic language-specific expansion for amounts, times, digits, and codes.
- Add dialectal Arabic, mixed-script Hindi/English, long-form, interruption, and telephony
  cases.
- Collect real MOS and same-speaker ratings with confidence intervals.
- Validate a multilingual speaker encoder against genuine/impostor distributions.
- Benchmark a permissively licensed Arabic candidate before commercial selection.
