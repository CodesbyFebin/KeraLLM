# Voice studio

Record a short Malayalam audio turn using the browser MediaRecorder or upload
an audio file. The authenticated gateway sends the actual bytes to the STT
endpoint, uses the transcript for a short text completion, then requests TTS
and persists an actual WAV asset. Stop recording after each turn; the browser
automatically stops at 60 seconds. Upload limit is 12 MiB.

This is a real **turn-based** pipeline, not a low-latency full-duplex Pipecat
implementation. There is no silence detection, barge-in, voice cloning or
streaming PCM. Pipecat and the specified Maya/IndicConformer adapters require
validated versions, transport and model contracts. Microphone access on a
deployed site requires HTTPS and user permission.

Test with natural Malayalam speech, code switching and noisy recordings once
providers are configured; no live ASR or TTS quality claims are made.
