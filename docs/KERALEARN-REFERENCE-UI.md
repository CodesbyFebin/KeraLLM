# KeraLLM reference UI and KeraLearn local review

The reference redesign is staged locally on `feat/keralearn-v1`, with no new PR. It uses the supplied KeraLLM screenshots as the visual target: compact dark-teal sidebar, lime active navigation, grid of modules, bilingual headings, dark cards, responsive mobile navigation, alphabet tiles and quiz feedback.

## What is real

- The dashboard routes directly to the existing Studio, authenticated KeraLab and cloud workspace. Browser capability and PWA cache labels describe actual capability/registration, never an inferred loaded model.
- The new course at `/studio/learn/index.html` uses the supplied alphabet and vocabulary files and the supplied real MP3 assets, not a TTS request. Counts: 13 vowels, 2 marks, 36 consonants, 6 chillu and 21 conjuncts (78 clips in total, 2,244,456 bytes). All 78 audio SHA-256 identities match between the two uploaded archives. The source archive identifies Sarvam bulbul:v3, voice neha, ml-IN. This is synthetic speech, not native-speaker recordings; native pronunciation review and distribution permission remain release gates.
- The course uses an on-device voice only for words without bundled clips; it reports unavailable audio rather than using a remote speech service. Listens increment only after successful playback. Quiz answer keys are generated from the lesson data, with deduplicated choices and actual answer feedback. Manglish is rule-based and approximate on unknown words.
- Progress is stored in localStorage; its own export/reset are available, and Studio's existing local workspace deletion also removes the separate course progress entry. Course assets and the locally packaged Malayalam font participate in the existing root service worker cache.
- KeraBench shows real recorded-example coverage (20/104), not a fabricated leaderboard. KeraTrain reports imported corpus results and proposed configurations, not active GPU training. KeraCreate directs media work to the authenticated cloud workspace, without a canned generated image. No live waveform is shown without actual audio samples. No fabricated model, competition or training results are introduced.

## Verification

```sh
pnpm typecheck
pnpm test
pnpm build
pnpm --filter @kerallm/web test:browser --grep '78 uploaded|real Manglish conversion|teal/lime reference theme'
pnpm --filter @kerallm/web test:lab --grep 'reference dashboard'
```

The static and server-backed interfaces share the visual palette. The reference's illustrative model readiness, synthetic graphics, GPU utilization, prize pool, rankings and performance figures are intentionally not reproduced as application facts.

The second uploaded clone archive supplies the exact base color tokens (`#04222B`, `#031B23`, `#072F3A`, `#B8E62E`) and KeraLLM mark. Local static Lucide 0.468.0 icons use the same glyphs referenced by that source, with the ISC license included. The archive's UI-only fake inference, microphone transcripts, download timers, leaderboard and GPU metrics are not integrated.

## Updated full-GIF reference (local review)

The newer `Kerallm+Full+Gif+Clone (1).tar.gz` adds a 15-screen tour, compact mobile header, Malayalam letter motif, and tour speed/navigation controls. The implementation links to the existing real module routes instead of replaying the reference's fabricated metrics. The offline-capable tour at `/studio/tour/index.html` provides manual frame selection, previous/next, play/pause, stop, 1.4 s and 0.33 s intervals and keyboard shortcuts. Opening a module is always a deliberate click. Browsing the tour itself never initiates inference, media recording, authenticated requests, model downloads or training jobs. The source GIF is not used as runtime output.

KeraLearn's `#quiz` deep link opens the real quiz. KeraLab's `#datasets` and `#competitions` URLs select the specified authenticated views but do not change the token gate. Tour files are in the existing public Studio pre-cache; Lab server features remain connection-dependent. The mobile dashboard puts logo and horizontally scrollable navigation on the same row, and adds the supplied Malayalam motif without replacing the actual corpus/lesson counts.

Additional automated checks:
```sh
pnpm test
pnpm --filter @kerallm/web test:browser --grep '15-step ecosystem tour'
pnpm --filter @kerallm/web test:lab --grep 'reference dashboard|tour links open'
```

The updated archive's timed voice playback state, canned notebook poems, invented execution durations, timer-based agent workflows, fake benchmark scores and remote Google Fonts imports are deliberately excluded. The reference is a visual guide, not evidence that remote or GPU capabilities have been executed.
