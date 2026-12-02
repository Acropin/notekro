<div align="center">

<img src=".github/notekro-logo.webp" alt="NoteKro" width="150" />

# NoteKro Voice Models

**Signed, offline-ready speech models for Hindi, English & Hinglish — delivered via GitHub Releases.**

[![Release](https://img.shields.io/github/v/release/Acropin/notekro?label=models&color=0D47A1)](https://github.com/Acropin/notekro/releases)
[![Pipeline](https://img.shields.io/github/actions/workflow/status/Acropin/notekro/release-models.yml?label=release%20pipeline)](https://github.com/Acropin/notekro/actions/workflows/release-models.yml)
[![Manifest](https://img.shields.io/badge/manifest-Ed25519%20Signed-1B5E20)](#verification)
[![Offline](https://img.shields.io/badge/runtime-100%25%20Offline-E65100)](#models)

</div>

---

## Models

| ID | Engine | Language | Asset | Size | License |
| :--- | :--- | :--- | :--- | ---: | :--- |
| `vosk-hi-small` | Vosk | Hindi | `.zip` | ~44 MB | Apache-2.0 |
| `vosk-en-small` | Vosk | English | `.zip` | ~41 MB | Apache-2.0 |
| `whisper-tiny-q5` | whisper.cpp | Hinglish | `.bin` (`q5_1`) | ~32 MB | MIT |
| `whisper-base-q5` | whisper.cpp | Hinglish | `.bin` (`q5_1`) | ~60 MB | MIT |
| `piper-hi` | Piper ONNX | Hindi | `.zip` | ~52 MB | MIT |
| `piper-en` | Piper ONNX | English | `.zip` | ~52 MB | MIT |

## Verification

- Manifest [`models.json`](models.json) + `models.json.sig` are **Ed25519** signed with per-asset **SHA-256** checksums.
- Published `models-v*` tags are immutable — always bump (`models-v2`, `models-v3`) for updates.

## Release Pipeline

```bash
python3 scripts/prepare_models_release.py --keygen   # Add private key as ED25519_PRIVATE_KEY_HEX secret
git tag models-v1 && git push origin models-v1       # Auto-fetch, checksum, sign & publish release
```
