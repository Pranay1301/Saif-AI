# Model research and selection log

Research was refreshed on 15 July 2026. Model cards and upstream repositories were used
as discovery evidence; only locally generated rows are treated as benchmark evidence.

| Candidate | Coverage/use | License | Decision |
|---|---|---|---|
| Chatterbox Multilingual V3, 0.5B | English, Arabic, Hindi; zero-shot cloning; CPU/MPS/CUDA | MIT | Highest-priority current candidate; English/Arabic retained in an isolated environment, Hindi attempted without a valid retained result |
| Kokoro-82M | English and Hindi voices in the official package; fixed voice | Apache-2.0 | Included for permissive, small, fast deployment |
| XTTS-v2 | English, Arabic, Hindi; zero-shot cloning | Coqui Public Model License | Included as a mature cloning baseline; non-commercial evaluation only |
| MMS-TTS | Arabic and Hindi fixed voices | CC-BY-NC-4.0 | Included as a very small/fast breadth baseline; not a commercial production choice |
| Indic Parler-TTS, 0.9B | Hindi plus 19 other Indic languages; controllable voice descriptions | Apache-2.0 | Not run: gated access and a 3.75 GB weight exceeded the remaining local disk budget after retaining evaluators |
| Fish Speech 1.5 | Arabic cloning, no listed Hindi support | CC-BY-NC-SA-4.0 | Not run: non-commercial and cannot cover the Hindi requirement |
| CosyVoice family | Strong streaming focus | Apache-2.0 code/models vary | Not run: upstream language coverage does not establish both Arabic and Hindi for this task |
| Chatterbox Turbo | Low-latency cloning | MIT | Not run: English-only; Kokoro already supplies the lightweight English control |

Sources:

- Chatterbox upstream: https://github.com/resemble-ai/chatterbox
- Chatterbox weights/model card: https://huggingface.co/ResembleAI/chatterbox
- Kokoro model card: https://huggingface.co/hexgrad/Kokoro-82M
- XTTS-v2 model card: https://huggingface.co/coqui/XTTS-v2
- XTTS-v2 license text: https://huggingface.co/coqui/XTTS-v2/blob/main/LICENSE.txt
- MMS Arabic model card: https://huggingface.co/facebook/mms-tts-ara
- MMS Hindi model card: https://huggingface.co/facebook/mms-tts-hin
- Indic Parler-TTS model card: https://huggingface.co/ai4bharat/indic-parler-tts
- Fish Speech 1.5 model card: https://huggingface.co/fishaudio/fish-speech-1.5
- CosyVoice upstream: https://github.com/FunAudioLLM/CosyVoice

## License consequence

“Free to download” is not the same as production-safe. XTTS-v2’s license permits only
non-commercial use of the model and its outputs; MMS and Fish Speech weights are also
non-commercial. Those models can be evaluated here but should not be recommended for a
revenue-generating product without a separate license. Kokoro, Chatterbox, and Indic
Parler have permissive weight licenses, subject to the usual legal review of all assets.
Indic Parler was researched but not benchmarked here.

## Why a router is still the likely production shape

Cloning, latency, and intelligibility do not peak in the same model. The runtime exposes
one adapter interface so a product can route by language and requirement: a small fixed
voice for latency-sensitive responses, and a cloning model only when identity is actually
required. Model selection must be gated by measured target status, not model-card prose.
