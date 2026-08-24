# ElevenLabs v3 — alternative voice route (validated on the FoKids brain ad, 2026-08-20)

Whole-narration regeneration with `eleven_v3` from an **Instant Voice Clone of the approved take** — a
third remedy beyond "rewrite script + regenerate clip" and "word-level splice": it re-renders every line
of a finished ad's narration in one pass while the video track stays bit-identical.

## When to use / when not

- **Character or off-screen narration** (stylized mouth or no mouth): ideal — no dub problem.
- **Words the clip model physically cannot say**: pronounced "azafrán" perfectly on the first take —
  the word Seedance failed 6/6 paid tries on another ad. Also "once activos pediátricos" clean.
- **Whole-narration replacement on a finished cut** whose voice sits in separate tracks from the bed.
- **NOT for an on-camera human mouth** — that is a dub; use the fix-mispronunciation-splice decision
  tree instead (mouth visible → regeneration only).

## API facts (probed, Creator tier)

- TTS: `POST https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128`,
  header `xi-api-key`. Body: `{"text", "model_id": "eleven_v3", "voice_settings": {"stability": 0.45,
  "similarity_boost": 0.9, "style": 0.35, "speed": 1.0}}`. Key in `keys/elevenlabs_key.txt`.
- `eleven_v3` supports Spanish (70+ languages); `eleven_v3_conversational` is the dialogue-tuned
  variant (untested here).
- **v3 audio tags steer delivery**: `[tired]`, `[rushed]`, `[soft]`, `[hopeful]`, `[pause]`, plus `...`
  ellipses — they came through audibly. Do not double a tone tag with prose delivery instructions.
- `speed` is a real, effective setting; 0.85–1.15 used here.
- **IVC clone**: `POST /v1/voices/add` multipart (name, description, files=audio,
  remove_background_noise=true) → `{voice_id, requires_verification: false}`. **Paid tier required**
  (Creator works; free tier refused).
- Cost: **~586 characters for a full 9-line, 50s ad** against 186k/month Creator quota — noise next to
  one video clip. Provisioning checks: `GET /v1/user` (tier, quota),
  `GET /v1/models` (confirm eleven_v3 + Spanish), `GET /v1/voices`.

## The accent comes from the clone, not the prompt

Clone from the **approved take of the same ad** (45s of concatenated Seedance narration was enough
reference). The regional variant — rioplatense here — is carried by the cloned reference; prompting
"Argentine Spanish" alone does not pin it. Speaker-sim of ELv3 takes vs the original: **0.72–0.79**
(method baseline 0.7–0.9 = same voice). Verify with resemblyzer `speaker_sim.py`, never F0/centroid.

## Pacing: v3 speaks faster than in-clip VO

- A speed-1.0 take came out 3.4s against a 6s slot the original filled with 5.95s of speech.
- **Measure SPEECH SPANS, not file durations** (RMS envelope, 50ms windows, threshold 12% of max).
- Fill slots with `speed 0.85–0.9` + `[pause]` tags + `...`, then re-measure.
- **Adjacent-line check before mixing**: speech end of line i vs speech start of line i+1. Overlap =
  stacked voices (regenerate the offender faster); gap > ~1.5s = dead air (slow it down).
- 3 of 9 lines needed a pacing regeneration on the first pass; takes cost cents — never ship pass one.

## QA loop (per take)

1. **Voxtral transcription** vs script, word for word — the same loop as this skill's main flow.
   Punctuation and digit-normalisation differences ("9" vs "nueve", comma vs colon) are ASR artifacts,
   not mispronunciations — judge word forms only.
2. **speaker_sim.py** vs the original narration embedding (clause-length takes, ≥1.3s of speech).
3. **Speech-span measurement** for pacing/slot fit and adjacent-line overlap.

## Remix recipe (finished cut, voice as separate tracks)

- Mix: `amix` of takes, each `adelay={slot_start_ms}|{slot_start_ms}`, `apad=whole_dur=<total>`,
  `volume ≈ 1.9` (ELv3 mp3s return quieter than a Seedance mix), plus original `bed.wav` at its
  original gain, `amix normalize=0`, `alimiter=limit=0.95`.
- Remux: `ffmpeg -i MASTER -i mix -map 0:v -map 1:a -c:v copy -c:a copy -movflags +faststart` —
  video bit-identical, bed and its ducking survive.
- **Rebuild subtitles from the NEW speech envelopes** (same envelope→chunk logic as the original subs
  build): never reuse old timings, the v3 spans differ line by line.
- Verify: `volumedetect` per slot (voice present everywhere), endcard music-only, every sub event
  inside its measured span.
