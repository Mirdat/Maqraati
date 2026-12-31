Recitation listener: it runs on the phone; recordings are never sent anywhere.

> This Quranic Teacher is an artificial-intelligence model that may make mistakes. It is intended for assistance only and must not be relied upon. It is not a replacement for a proficient, authorized teacher, because the Quran is only received through oral transmission (mushafahah).
>
> هذا المعلّم القرآني نموذج ذكاء اصطناعي قد يخطئ؛ فهو للإعانة فقط ولا يُعتمد عليه، وليس بديلاً عن معلّمٍ مُتقِنٍ مُجاز؛ لأنّ القرآن لا يُؤخذ إلا بالمشافهة.

- Model: [obadx/muaalem-fastconformer-base-v1](https://huggingface.co/obadx/muaalem-fastconformer-base-v1), Copyright (c) 2025 obadx, [Quran Muaalem License 1.1](LICENSE-QML.txt) (Apache 2.0 with conditions: the notice above, no advertisements in the app, use according to the Sharia, free access). Converted to ONNX with int8 weights (`scripts/asr/export2.py`, `quant2.py`, `shrink.py`); kept in the branch `asr-model-2`.
- `ph.js`: the text of the mushaf (Hafs) as the sounds that are heard, going on, stopping and starting. `core.js`: where each word is read; whether another letter or vowel would fit the sound better than the text; what was read in place of a word or added to it. `worker.js`: both, off the main thread.
- How the limits in `core.js` were chosen (`scripts/asr/`): `text.js` holds right recitations against a text with one letter or vowel changed (every plain change should be found), `splice.js` puts a word of the same reciter that differs in one sound into an ayah, `hear.js` with `jobs.js` runs over whole recitations of the Quran by imams (nothing should be found), and `sets.py` takes readers whose mistakes were judged by people. `e2e.py`: the whole app in Chrome.
- ONNX Runtime Web 1.24.2 (MIT, Microsoft) in `ort-1.24.2/`. Mel filters `fb.bin`: NVIDIA NeMo's front-end.
