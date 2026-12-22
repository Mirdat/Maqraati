Recitation listener — runs on the phone; recordings are never sent anywhere.
- Model: Quranic character-level CTC (FastConformer), https://huggingface.co/mrmuminov/quran-fastconformer-ctc-ar (CC-BY-4.0), derived from
  NVIDIA stt_ar_fastconformer_hybrid_large_pcd_v1.0 (CC-BY-4.0). Kept in the `asr-model` branch, convolution weights stored as int8.
- ONNX Runtime Web 1.24.2 (MIT, Microsoft) in `ort-1.24.2/`.
It is a transcription model, not a teacher: its marks are hints to listen again, not a verdict on the recitation.
