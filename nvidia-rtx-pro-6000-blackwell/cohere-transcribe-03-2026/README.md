# Cohere Transcribe (one RTX PRO 6000 Blackwell)

[`CohereLabs/cohere-transcribe-03-2026`](https://huggingface.co/CohereLabs/cohere-transcribe-03-2026),
served from onprem-ai's mirror on one RTX PRO 6000 Blackwell GPU with vLLM.

## The model

Cohere, a [Canadian AI company](https://the-decoder.com/cohere-releases-open-source-model-that-tops-speech-recognition-benchmarks/),
released Transcribe on [2026-03-26](https://cohere.com/blog/transcribe) as a 2B-parameter speech
recognition model under the Apache 2.0 license, trained from scratch on 14 languages. It is
[Cohere's first audio model](https://huggingface.co/blog/CohereLabs/cohere-transcribe-03-2026-release):
a Conformer encoder with a lightweight decoder rather than a language model with audio added on.
At release it took
[first place on Hugging Face's Open ASR Leaderboard](https://cohere.com/blog/transcribe) for
English with an average word error rate of 5.42%, ahead of Whisper Large v3, ElevenLabs Scribe
v2 and Qwen3-ASR-1.7B ([TechCrunch](https://techcrunch.com/2026/03/26/cohere-launches-an-open-source-voice-model-specifically-for-transcription/)).

## Image

`onpremai/vllm-audio:0.19.0`, pinned by digest and built from `runtime/Dockerfile`: the engine's
own image `vllm/vllm-openai:v0.19.0` with the audio packages it lacks (librosa, soundfile, av and
what they depend on), each pinned by version and SHA-256 in `runtime/requirements.txt`. Nothing is
downloaded when the model starts.

## License

Apache License 2.0, in `licenses/source-0-LICENSE.txt`.
