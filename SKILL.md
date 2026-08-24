---
name: tts-pronunciation-qa
description: >-
  Fix mispronounced generated speech (TTS/VO) before delivery.
---

# TTS pronunciation QA

Generated speech is not what the script says — it is what the model rendered. The rendered audio is
the ground truth. Never deliver a speaking beat without transcribing it first.## The loop

1. Extract mono 16k wav from the clip: `ffmpeg -i clip.mp4 -vn -ac 1 -ar 16000 out.wav`.
2. Transcribe verbatim (recipe below).
3. Diff transcript vs script. Judge WORD FORMS only (see reading rules).
4. Any deviation → rewrite the line with a pronunciation-safe phrasing (table below), regenerate the
   beat, re-transcribe. Budget one or two pronunciation-fix regenerations per speaking beat; a
   transcription costs cents, a 30s Seedance beat ~$7 — the asymmetry makes the loop cheap.
5. Only deliver when transcript == script modulo digit normalization.

## Transcription recipe (OpenRouter)

- Model: `mistralai/voxtral-small-24b-2507` — verbatim Spanish transcription that PRESERVES
  mispronunciations.
- `openai/gpt-4o-mini-audio-preview` is NOT a valid OpenRouter model id (400 "not a valid model
  ID"). When unsure, GET `/api/v1/models` and pick an audio-input model (e.g. `openai/gpt-audio`,
  `openai/gpt-audio-mini`, the voxtral family).
- Request: `/api/v1/chat/completions`, user content =
  `[{"type":"input_audio","input_audio":{"data":<base64 wav>,"format":"wav"}},
    {"type":"text","text":"Transcribe verbatim."}]`.
- System prompt: "Transcribe the Spanish audio EXACTLY as pronounced, word for word, preserving
  mispronunciations. Output only the transcription."
- A language-NEUTRAL prompt ("Transcribe verbatim.") makes Voxtral TRANSLATE the Spanish audio into
  English — it reads as a total VO failure and is not. Pin the language in the system prompt, every time.

## Reading the transcript

- Voxtral normalizes numbers to digits ("uno a cuatro" → "1 a 4"): normalization, NOT an error.
- Real errors show as wrong word forms: "puntuás/puntuyas", "alar", "Descúbralo".

## Observed manglings (2026-08, es-419 female Seedance VO) and safe rewrites

| Script said         | Rendered as           | Safe rewrite                 |
|---------------------|-----------------------|------------------------------|
| "puntúas de X a Y"  | "puntuás / puntuyas"  | "tu resultado va de X a Y"   |
| "pasar por alto"    | "pasar por alar"      | "ignorar"                    |
| "enmascararlos"     | ok but fragile        | "ocultarlos"                 |
| "Descúbrelo ahora"  | "Descúbralo ahora"    | "Descubre ahora"             |
| "entumecida"        | "entumelada"          | "sentía un vacío emocional"  |
| "entumecimiento"    | "entumelimiento"      | "vacío emocional" (noun)     |
| "posponía"          | "pospuniva"           | "lo dejaba para después"     |
| "Huía de todo"      | "Huella de todo"      | "Lo dejaba todo para después"|
| "azafrán"           | "azafrón / asafrán"   | NOT fixable by prompt: 5 paid Seedance tries (explicit "nunca azafron" + ref-audio of correct pronunciation) ALL rendered azafrón/asafrón or dropped the word. Fix by word-splice (below), or regenerate the whole narration with ElevenLabs v3 off an IVC clone of the approved take — it said "azafrán" perfectly on take one (see **references/elevenlabs-v3.md**). |

The c→l collapse hits the whole "entumec-" family; "vacío emocional" (masculine noun) is safe.

## Word-splice fix (when the VO model CANNOT say the word)

If regenerations keep mangling one word and the shot has NO mouth on camera (product/hand shots),
fix the audio, not the video (~$0.001 vs $1.63/clip):
1. Synthesize the word/phrase with a cheap TTS that says it right. OpenRouter `openai/gpt-audio-mini`
   works but REQUIRES `stream:true` + `audio.format:"pcm16"` (24kHz mono; wrap as wav; non-stream
   wants wav but stream wants pcm16). ~$0.001/phrase. Reuse free prior TTS test takes in
   out/verify/tts_test/ when available. Voxtral-verify the snippet alone first.
2. CRITICAL — replace the WHOLE clause, not just the word. Word-onset detection via RMS envelope
   MISSES the low-energy vowel onset ("a-" of "azafrón" starts ~0.1s before the 15%-max threshold
   crossing). A window that starts "at the word" leaves the original onset under the new word →
   listeners hear "azazafrán" (the exact bug observed 2026-08). Instead: pick a window from the
   silence BEFORE the clause start to the silence AFTER the clause end (comma pause), and replace
   that span with a single continuous TTS take of the whole clause ("Con azafrán,") so the seam
   lands on natural pauses and no original audio of the mangled word survives.
3. Pick the take whose timbre is closest to the in-clip VO: compare spectral centroid + F0
   (numpy autocorr 80-400Hz) on the word region; within ~10% centroid is fine. gpt-audio-mini
   voices: nova is warmest/closest to a Seedance rioplatense female (centroid ~1050 vs ~1150).
4. Splice at the VIDEO's native rate/channels (extract wav 48k/2ch, edit, remux `-c:v copy -c:a aac`):
   loudness-match the snippet to the original clause RMS, 12ms fades on snippet, 10ms ramp-down/up
   envelope on the replaced window (bed under VO is ~-17dB, so the bed gap is inaudible; do NOT try to
   re-add the music bed from disk — the bed mixed into the final often does NOT match any saved bed
   file, corr ~0.2). Optional highpass=110/lowpass=9000 tilt to sit the clean TTS into the phone-mic
   character.
5. Voxtral-transcribe the fixed region from the REMUXED file; diff the rest of the ad (max sample diff
   ≈ 0 outside the window).
6. Check the burned-in subtitle word timings (extract the .ass / read frames) and place the TTS clause
   so it keeps the same lead/lag relationship the original VO had with the captions.

## ASR-captioning rule (Captions app burns its OWN transcription)

When subtitles come from an ASR renderer, the BURNED text is what the ASR heard, not the script.
If grammar and likely-ASR output disagree (e.g. "la vida se sentía vacía" burned as "vacío"), the
ad shows a visible gender error. Fix by making the sentence's grammar match what the VO renders:
prefer masculine/neutral subjects ("Todo se sentía vacío, así que lo llené de…") so script, audio
and burned caption all agree. Verify with a 9:16 probe clip BEFORE captioning the full cut.

## Authoring rules for TTS-safe Spanish copy

- Avoid esdrújula verbs with enclitic pronouns (Descúbrelo, escúchalo, cuéntaselo) — the stress
  collapses. Use clitic-free phrasings ("Descubre ahora").
- Avoid voseo-ambiguous forms (puntúas) — the model drifts to "puntuás". Prefer periphrastic
  constructions ("tu resultado va de…").
- Prefer common, high-frequency synonyms over literary ones ("ocultar" over "enmascarar",
  "ignorar" over "pasar por alto").
- Keep the user's bar: perfect pronunciation; a small script rewrite is always acceptable, a
  mispronunciation never is.

## Whole-narration regeneration route: ElevenLabs v3 (character / off-screen VO)

When the clip model cannot say a word at all, or the whole narration needs a new pass on a finished
cut (character narrator, no human mouth on camera), regenerate all lines with `eleven_v3` from an
**Instant Voice Clone of the approved take** instead of splicing word by word: video track stays
bit-identical, cost is cents, and it pronounced "azafrán" perfectly on take one. The regional accent
comes from the cloned reference, not the prompt. **Measure speech spans, not file durations** — v3
speaks faster than in-clip VO; check adjacent-line overlap before mixing and rebuild the subtitles
from the new envelopes. Full recipe: **`references/elevenlabs-v3.md`**.

## Integration

Video-ad pipelines (e.g. `ad-reskin-pipeline`) should call this after generating each speaking
beat and before assembly/captioning, so subtitles match the FINAL spoken wording — update the
vo-layout / caption source text whenever the script is rewritten. The ad also ships with a
continuous music bed (Seedance ambience is uneven across clips): synthesise it offline with
`scripts/make_music_bed.py`, mix at ~0.18 with `amix … normalize=0`, and verify the VO still
transcribes verbatim over the bed before delivery.
