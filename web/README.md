---
title: lilnormalizer
emoji: 🔊
colorFrom: blue
colorTo: indigo
sdk: static
pinned: false
license: mit
models:
- skypro1111/lilnormalizer-uk
- skypro1111/lilnormalizer-pl
datasets:
- skypro1111/lilnormalizer-uk-dataset
- skypro1111/lilnormalizer-pl-dataset
short_description: In-browser multi-language TTS normalizer (UK & PL, WASM)
---

# lilnormalizer — Multi-Language In-Browser WASM Demo

🌐 **English** · [Українська](README.uk.md) · [Polski](README.pl.md)

**Pure-neural TTS text normalizer** running **100% locally inside your browser** via `onnxruntime-web` (WASM SIMD, FP32 KV-cached ONNX). Switch languages on the fly — curated examples, UI labels, and browser-cached ONNX models swap automatically. Zero server calls: your text never leaves your device.

### Supported Languages

| Language | Model (`Apache-2.0`) | Dataset (`CC-BY-4.0`) | Source Code (`MIT`) | Params |
|---|---|---|---|---:|
| 🇺🇦 **Ukrainian (`uk`)** | [skypro1111/lilnormalizer-uk](https://huggingface.co/skypro1111/lilnormalizer-uk) (`v10`) | [skypro1111/lilnormalizer-uk-dataset](https://huggingface.co/datasets/skypro1111/lilnormalizer-uk-dataset) | [github.com/skypro1111/lilnormalizer-uk](https://github.com/skypro1111/lilnormalizer-uk) | `12.69M` |
| 🇵🇱 **Polish (`pl`)** | [skypro1111/lilnormalizer-pl](https://huggingface.co/skypro1111/lilnormalizer-pl) (`v3`) | [skypro1111/lilnormalizer-pl-dataset](https://huggingface.co/datasets/skypro1111/lilnormalizer-pl-dataset) | [github.com/skypro1111/lilnormalizer-pl](https://github.com/skypro1111/lilnormalizer-pl) | `13.13M` |

Tip: link directly to a language via `?lang=uk` or `?lang=pl`.
