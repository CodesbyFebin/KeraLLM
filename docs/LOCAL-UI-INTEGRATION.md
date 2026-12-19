# Local UI reference integration

The uploaded `kerallm-local-ui (1).zip` contains source, a separately compiled
standalone app and screenshots; it does not contain the GGUF or its server.
It is a design and workflow reference, not a drop-in server implementation.
Archive SHA-256: `eced4675efee14a1b3a1302665f29f3c8a21c7342f9bc3d150e9a5b84b179540`.

## Integrated behavior

- KeraVoice embeds the same authenticated Sarvam panel that also appears on
  the Sarvam API page. It shares the existing bearer token and cloud-consent
  gate, and keeps the textarea, recording, result and audio controls in a
  single DOM subtree. The microphone waveform samples an actual local
  MediaStream and is hidden when not recording. A request has an indeterminate
  waiting indicator; no artificial percentage or latency is shown. The
  synthesized WAV is played with standard audio controls, and duration is
  read from the browser's actual decoded media metadata.
- KeraHub reports the selected/saved GGUF filename and actual byte size (not
  checkpoint provenance). Separate unavailable cards identify untrained or
  unpublished KeraLLM and KeraVoice checkpoints. All existing upstream
  inference engines are retained.
- KeraTrain uses the hash-bound full-document CPT token profile, not the
  archive's reported 451,032. That specific artifact has 357,043 tokens;
  100M and 500M targets need approximately 280.1 and 1,400.4 times this
  corpus, respectively. Neither target is a model quality guarantee.
- KeraCreate describes the missing bundled image/video weights and routes to
  the configured authenticated media services instead of generating a fake
  image. A competitions screen directs users to the genuine authenticated
  KeraLab server; Pages shows its connected-service requirements.
- The existing KeraLearn, KeraBench, local SQL, private datasets, notebook
  isolation and authenticated competition exact-match scoring are not replaced.

## Deliberately excluded archive code

The standalone source refers to `/api/local/state`, `/engine/models/stories15M.gguf`
and sends requests without authentication to `/api/sarvam/tts` and
`/api/sarvam/stt`, which are not part of the integrated production architecture. Its server-supplied
file names are interpolated into innerHTML, opening an unnecessary XSS
surface; its chat streaming count increments per received chunk and falls
back to whitespace counts, which are not actual model tokens. Its initial
model auto-load and smoke-test model branding are not adopted.

All connected speech uses KeraLLM's existing consented, bearer-authenticated
`/api/cowork/sarvam/*` gateway. The GitHub Pages version is local-only.
The standalone archive's reported speech output and benchmark throughput are
not reproduced or promoted as verified results here. A live Sarvam account
and deployed gateway are required to validate actual remote TTS/STT. The
tests verify actual HTTP authentication and unavailable-provider behavior
without generating mocked transcripts or audio output.
