# tts-pronunciation-qa

A [Hermes Agent](https://hermes-agent.nousresearch.com/) skill for **fixing mispronounced generated speech (TTS/VO) before delivery**. Built and validated on Spanish (rioplatense) video-ad production, but the loop is language-agnostic.

## What it does

Generated speech is not what the script says — it is what the model rendered. The rendered audio is the ground truth. This skill enforces: **never deliver a speaking beat without transcribing it first.**

- **The QA loop** — extract 16k mono wav → transcribe verbatim with `mistralai/voxtral-small-24b-2507` (it preserves mispronunciations) → diff against the script → fix and re-transcribe until clean.
- **Word-splice fix** — when the VO model cannot say a word at all, replace the whole *clause* (silence-to-silence window, never just the word — word-onset detection misses low-energy vowel onsets) with a cheap TTS take of that clause, loudness-matched and EQ'd to sit in the mix.
- **ElevenLabs v3 whole-narration route** (`references/elevenlabs-v3.md`) — regenerate the entire narration off an **Instant Voice Clone** of an approved take: character/off-screen narration re-rendered in one pass while the video track stays bit-identical. Covers IVC upload, v3 voice settings, audio-tag delivery control, pacing (v3 speaks faster than in-clip VO — measure speech spans, not file durations), speaker-similarity QA, and the final remix recipe (`adelay` per slot, `amix normalize=0`, `alimiter`, remux `-c:v copy`).
- **Observed-mangling tables** — real failure modes of Spanish VO models (e.g. "azafrán" → "azafrón/asafrán", clitic stress collapses like "Descúbrelo" → "Descúbralo") with pronunciation-safe rewrites.
- **ASR-captioning rule** — when subtitles come from an ASR renderer, the burned text is what the ASR *heard*; author the script so grammar, audio and burned caption all agree.

## Install

```bash
hermes curator adopt --from /path/to/tts-pronunciation-qa
# or simply copy into your skills tree:
cp -r tts-pronunciation-qa ~/.hermes/skills/media/
```

## Files

```
SKILL.md                      # the loop, reading rules, splice recipe, authoring rules
references/elevenlabs-v3.md   # ElevenLabs v3 + IVC clone route (API facts, pacing, QA, remix)
scripts/make_music_bed.py     # offline continuous music bed for the final mix
```

## Related

Companion skill to [`ad-reskin-pipeline`](https://github.com/juanma1907/ad-reskin-pipeline) — its stage 4v ("narration first in ElevenLabs, clips off that voice") is built on the elevenlabs-v3 route documented here.
