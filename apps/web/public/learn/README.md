# KeraLearn

Malayalam script practice that runs with no build step and no network.

- **78 items**: 13 vowels, 2 marks, 36 consonants, 6 chillu, 21 conjuncts
- **78 recorded clips** in `data/audio/`, generated with Sarvam TTS (bulbul:v3, voice `neha`, `ml-IN`). Each clip says the letter and its example word, e.g. അ → "അ. അമ്മ."
- Vocabulary, quiz, Manglish transliteration and progress tracking (localStorage)
- A 13-question self-test that runs on load and reports on the page

Served statically from `public/learn/`, so it is available at `/learn/` with no
routing changes. Audio and data are relative paths, so it works under any base path.

The browser voice (`speechSynthesis`) is only a fallback for words outside the
alphabet — on most machines no Malayalam voice is installed, and the ones that exist
mispronounce conjuncts.

Regenerate the audio with the Sarvam TTS script in the main KeraLLM tree if the
script data changes; `data/audio/<group>-<index>.mp3` must match the item order in
`data/alphabet.json`.
