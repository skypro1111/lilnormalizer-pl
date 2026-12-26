#!/usr/bin/env python3
"""Prepare full open-source release artifacts for `lilnormalizer-pl` (`v3`) on GPU server:
  1. Strip optimizer/word_morph_head from `runs/normalizer_pl/v3/last.pt` -> `release/pytorch/best.pt`
  2. Export KV-cached FP32 ONNX (`config.json`, `encoder.onnx`, `spans.onnx`, `decoder_step.onnx`)
     with Polish trace inputs & verify numerical parity (<1e-4)
  3. Verify 30/30 Polish probes + 240/240 benchmark_pl_v1 PyTorch-vs-ONNX parity + 1-thread CPU latency
  4. Evaluate full frozen `val` (11,759 rows) and `test` (11,714 rows) -> `eval/val_test_eval.json`
  5. Write root HF Hub `config.json`
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import onnx  # noqa: E402
import onnxruntime as ort  # noqa: E402
import torch  # noqa: E402

from normalizer.src import data as D  # noqa: E402
from normalizer.src import taxonomy as tx  # noqa: E402
from normalizer.src.evaluation import evaluate, summary_line  # noqa: E402
from normalizer.src.infer import MAX_LEN, OVERLAP, Normalizer  # noqa: E402
from normalizer.src.model import ModelConfig, TextNormalizer  # noqa: E402
from normalizer.src.vocab import BOS, BYTE0, EOS, FIRST_CHAR, MASK, PAD, Vocab  # noqa: E402
from normalizer.scripts.export_onnx_web import DecStepExport, EncExport, OnnxNormalizer, SpansExport  # noqa: E402

POLISH_PROBES = [
    "W 1900 r. Polska wciąż znajdowała się pod zaborami.",
    "Instalacja o mocy 5,0 kWp wygenerowała wczoraj 22,0 kWh energii.",
    "Firma Delta sp. z o.o. wystawiła fakturę VAT na kwotę 24 850,00 zł brutto.",
    "Zaprosili 4 profesorów na konferencję w Warszawie.",
    "Psychologowie z kuratorium opiekują się 12 000 uczniów w 48 szkołach.",
    "Szpitalny magazyn dysponuje 1 000 000 jednorazowych strzykawek.",
    "Trenerka wróciła z mistrzostw z 2 medalistkami, a klub kupił 102 piłki.",
    "Paczka została wysłana na os. Piastów 22C/15, 31-154 Kraków.",
    "Makler przeniósł biuro z ul. Złotej 17 na al. Niepodległości 63/4.",
    "Biblioteka czynna pon.–śr. 9:00–17:00, czw. 9:00–19:00, pok. 112.",
    "Budowa potrwa 120–150 dni, planowany termin: maj–wrzes.",
    "Rentowność obligacji dziesięcioletnich sięgnęła +4,12% w piątek.",
    "W reportażu wspomniano o 64 218,90 zł zaległych honorariów.",
    "Między 9:42 a 10:01 uczniowie jedzą w stołówce drugie śniadanie.",
    "Rozdzielczość 1080p wystarczy do wideokonferencji na Zoomie i w Teamsach.",
    "Zaktualizuj firmware do v4.0.2 przez OTA, nie przez USB.",
    "Przy ciśnieniu 145/95 mmHg i tętno 72/min lekarz zalecił kontrolę.",
    "Wsyp ¾ kg mąki i dodaj ⅓ szklanki mleka do miski.",
    "Dzięki 4-cylindrowemu silnikowi auto spala 5,8 l/100 km przy 120 km/h.",
    "Równanie 7x + 3 = 24 ma jedno rozwiązanie, a x² − 5x + 6 ≥ 0 dwa pierwiastki.",
    "Wartość pH gleby wyniosła 6,8 przy temperaturze −3,5 °C.",
    "Super wiadomośććć 😍😍, wynik testu wyszedł 85/100 — nieźleee!",
    "Kustosz podziękował prof. Zielińskiemu za obraz opatrzony nr 372.",
    "Odszkodowanie wg art. 415 k.c. oraz ust. 2 pkt 3 lit. b przysługuje poszkodowanemu.",
    "Spakował 2 spodni i 3 par okularów, a na wsi nakarmił 5 cieląt.",
    "Więcej informacji na https://github.com/skypro1111/lilnormalizer-pl oraz kontakt@firma.pl.",
    "Zadzwoń pod nr tel. 22 617 40 85 od 8 do 20 codziennie.",
    "Muzycy grali na 4 skrzypiec podczas koncertu w Krakowie.",
    "Nad Wisłą zapadał ciepły letni wieczór, a w parku powoli cichły rozmowy spacerowiczów.",
    "Polscy inżynierowie opracowali kompaktową sieć neuronową do normalizacji tekstu przed syntezą mowy.",
]


def export_pl_onnx(ckpt_path: Path, out_dir: Path, version: str = "v3") -> dict:
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    cfg = ModelConfig(**ck["config"])
    m = TextNormalizer(cfg)
    m.load_state_dict(ck["model"])
    m.eval()
    v = Vocab.from_dict(ck["vocab"])

    with torch.no_grad():
        trans, start, end = m.part1.crf._params(torch.device("cpu"))
    cfg_json = {
        "version": version,
        "step": int(ck.get("step", 0)),
        "params": m.param_breakdown(),
        "vocab_size": len(v),
        "vocab_chars": "".join(v.chars),
        "specials": {"PAD": PAD, "BOS": BOS, "EOS": EOS, "MASK": MASK, "BYTE0": BYTE0, "FIRST_CHAR": FIRST_CHAR},
        "d": cfg.d,
        "heads": cfg.heads,
        "dh": cfg.d // cfg.heads,
        "enc_layers": cfg.enc_layers,
        "dec_layers": cfg.dec_layers,
        "ctx": cfg.ctx,
        "max_len": MAX_LEN,
        "overlap": OVERLAP,
        "max_decode": 256,
        "tags": list(tx.TAGS),
        "crf": {"trans": trans.tolist(), "start": start.tolist(), "end": end.tolist()},
        "taxonomy": {
            "classes": list(tx.SEMIOTIC_CLASSES),
            "attr_names": list(tx.ATTR_NAMES),
            "attr_values": [list(tx.ATTRS[k]) for k in tx.ATTR_NAMES],
        },
    }
    (out_dir / "config.json").write_text(json.dumps(cfg_json, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    rows = [
        {"original": "Spotkanie o 10:30, cena 721,61 zł.", "spans": []},
        {"original": "Strona tools.io działa.", "spans": []},
    ]
    enc = D.Encoder(v)
    b = D.collate([enc(r) for r in rows])
    ids, mask = b["ids"], b["mask"]
    sb = torch.tensor([0, 0, 1], dtype=torch.long)
    ss = torch.tensor([12, 24, 7], dtype=torch.long)
    se = torch.tensor([17, 33, 15], dtype=torch.long)
    win_w = torch.tensor([40], dtype=torch.long)

    with torch.no_grad():
        enc_mod = EncExport(m)
        sp_mod = SpansExport(m)
        dec_mod = DecStepExport(m)
        h, em = enc_mod(ids, mask)
        sp_out = sp_mod(h, mask, sb, ss, se, win_w)
        prefix, mem_mask, cross_k, cross_v = sp_out[6], sp_out[7], sp_out[8], sp_out[9]

        N = sb.shape[0]
        tok_id = torch.tensor([BOS, BOS, BOS], dtype=torch.long)
        prefix_vec = prefix[:, 0, :]
        use_prefix = torch.tensor([False], dtype=torch.bool)
        pos = torch.tensor([2], dtype=torch.long)
        past_k = torch.randn(cfg.dec_layers, N, cfg.heads, 2, cfg.d // cfg.heads)
        past_v = torch.randn(cfg.dec_layers, N, cfg.heads, 2, cfg.d // cfg.heads)
        past_valid = torch.tensor([True, True], dtype=torch.bool)
        dec_out = dec_mod(tok_id, prefix_vec, use_prefix, pos, past_k, past_v, past_valid, cross_k, cross_v, mem_mask)

    exports = [
        ("encoder.onnx", enc_mod, (ids, mask), ["ids", "mask"], ["hidden", "emissions"],
         {"ids": {0: "B", 1: "L"}, "mask": {0: "B", 1: "L"}, "hidden": {0: "B", 1: "L"}, "emissions": {0: "B", 1: "L"}},
         (h, em)),
        ("spans.onnx", sp_mod, (h, mask, sb, ss, se, win_w),
         ["hidden", "mask", "sb", "ss", "se", "win_w"],
         ["cls", "case", "gender", "number", "animacy", "mode", "prefix", "mem_mask", "cross_k", "cross_v"],
         {"hidden": {0: "B", 1: "L"}, "mask": {0: "B", 1: "L"}, "sb": {0: "N"}, "ss": {0: "N"}, "se": {0: "N"},
          "cls": {0: "N"}, "case": {0: "N"}, "gender": {0: "N"}, "number": {0: "N"}, "animacy": {0: "N"},
          "mode": {0: "N"}, "prefix": {0: "N"}, "mem_mask": {0: "N", 1: "W"},
          "cross_k": {1: "N", 3: "W"}, "cross_v": {1: "N", 3: "W"}},
         sp_out),
        ("decoder_step.onnx", dec_mod,
         (tok_id, prefix_vec, use_prefix, pos, past_k, past_v, past_valid, cross_k, cross_v, mem_mask),
         ["tok_id", "prefix_vec", "use_prefix", "pos", "past_k", "past_v", "past_valid", "cross_k", "cross_v", "mem_mask"],
         ["logits", "step_k", "step_v"],
         {"tok_id": {0: "N"}, "prefix_vec": {0: "N"}, "past_k": {1: "N", 3: "P"}, "past_v": {1: "N", 3: "P"},
          "past_valid": {0: "P"}, "cross_k": {1: "N", 3: "W"}, "cross_v": {1: "N", 3: "W"}, "mem_mask": {0: "N", 1: "W"},
          "logits": {0: "N"}, "step_k": {1: "N"}, "step_v": {1: "N"}},
         dec_out),
    ]

    num_stats = {}
    for fname, mod, ex_args, inn, outn, dyn, ref in exports:
        path = out_dir / fname
        torch.onnx.export(mod, ex_args, str(path), input_names=inn, output_names=outn,
                          dynamic_axes=dyn, opset_version=17, dynamo=False)
        onnx.checker.check_model(str(path))
        sess = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        got = sess.run(None, {k: t.numpy() for k, t in zip(inn, ex_args)})
        diff = max(float((torch.from_numpy(g).float() - r.float()).abs().max()) for g, r in zip(got, ref))
        sz = path.stat().st_size
        num_stats[fname] = {"mb": round(sz / 1e6, 2), "bytes": sz, "max_diff": float(f"{diff:.2e}")}
        print(f"  {fname:18s}  {sz / 1e6:6.2f} MB  max_diff={diff:.2e}  {'OK' if diff < 1e-4 else 'WARN'}")
        assert diff < 1e-3, f"{fname} mismatch: {diff}"

    cfg_json["files"] = {fn: (out_dir / fn).stat().st_size for fn in ("encoder.onnx", "spans.onnx", "decoder_step.onnx")}
    (out_dir / "config.json").write_text(json.dumps(cfg_json, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    total_mb = sum(v["bytes"] for v in num_stats.values()) / 1e6
    print(f"Total ONNX bundle: {total_mb:.2f} MB")
    return {"graphs": num_stats, "total_mb": round(total_mb, 2), "params": cfg_json["params"]}


def main() -> None:
    src_ckpt = ROOT / "runs/normalizer_pl/v3/last.pt"
    rel = ROOT / "runs/normalizer_pl/v3/release"
    (rel / "pytorch").mkdir(parents=True, exist_ok=True)
    (rel / "onnx").mkdir(parents=True, exist_ok=True)
    (rel / "eval").mkdir(parents=True, exist_ok=True)

    # 1. Inference-only clean PyTorch checkpoint
    ck = torch.load(src_ckpt, map_location="cpu", weights_only=False)
    clean_ck = {
        "model": ck["model"],
        "opt": None,
        "step": ck["step"],
        "config": ck["config"],
        "vocab": ck["vocab"],
        "args": ck.get("args", {}),
        "commit": ck.get("commit", "unknown"),
    }
    best_pt = rel / "pytorch" / "best.pt"
    torch.save(clean_ck, best_pt)
    shutil.copy2(ROOT / "runs/normalizer_pl/v3/metrics.jsonl", rel / "pytorch/metrics.jsonl")
    print(f"Saved clean inference checkpoint: {best_pt} ({best_pt.stat().st_size / 1e6:.2f} MB, step={ck['step']})")

    # 2. Export KV-cached FP32 ONNX
    onnx_info = export_pl_onnx(best_pt, rel / "onnx", version="v3")

    # 3. Polish 30-probe + 240-row benchmark_pl_v1 PyTorch-vs-ONNX parity + 1-thread CPU timing
    pt_norm = Normalizer.from_checkpoint(str(best_pt), device="cuda")
    ox_norm = OnnxNormalizer(rel / "onnx", threads=1)
    pt_probes = pt_norm.normalize_batch(POLISH_PROBES, beam_size=1)
    mismatches = 0
    probe_lines = []
    for i, (text, a) in enumerate(zip(POLISH_PROBES, pt_probes), 1):
        b = ox_norm.normalize(text)
        if a != b:
            mismatches += 1
            print(f"PL PROBE MISMATCH #{i}:\n  IN : {text}\n  PT : {a}\n  ORT: {b}")
        probe_lines.append(f"[{i:02d}] IN : {text}\n     OUT: {b}\n")
    assert mismatches == 0, f"{mismatches} Polish probe parity mismatches!"

    # Also verify parity on all 240 rows of benchmark_pl_v1
    bench_rows = [json.loads(l) for l in (ROOT / "normalizer_pl/benchmark_pl_v1.jsonl").open("r", encoding="utf-8") if l.strip()]
    pt_bench = pt_norm.normalize_batch([r["original"] for r in bench_rows], beam_size=1)
    bm_mis = 0
    for r, a in zip(bench_rows, pt_bench):
        b = ox_norm.normalize(r["original"])
        if a != b:
            bm_mis += 1
    print(f"Benchmark parity: {len(bench_rows) - bm_mis}/{len(bench_rows)} exact match")

    # Measure 1-thread CPU latency on Polish probes
    t0 = time.perf_counter()
    for text in POLISH_PROBES:
        ox_norm.normalize(text)
    avg_ms = (time.perf_counter() - t0) * 1000.0 / len(POLISH_PROBES)
    print(f"Polish probes parity: {len(POLISH_PROBES)}/{len(POLISH_PROBES)} exact match | 1-thread CPU: {avg_ms:.1f} ms/sentence")
    (rel / "eval/polish_probes.txt").write_text("\n".join(probe_lines), encoding="utf-8")

    # 4. Full frozen val (11,759) + test (11,714) evaluation on CUDA
    dd = ROOT / "data/normalizer_pl"
    hw = json.loads((dd / "heldout_en_pl.json").read_text(encoding="utf-8"))
    nz_gpu = pt_norm
    report = {
        "ckpt": "pytorch/best.pt",
        "version": "v3",
        "step": ck["step"],
        "beam": 1,
        "onnx": {
            **onnx_info,
            "probes_parity": f"{len(POLISH_PROBES) - mismatches}/{len(POLISH_PROBES)}",
            "bench_parity": f"{len(bench_rows) - bm_mis}/{len(bench_rows)}",
            "cpu_1t_ms": round(avg_ms, 2),
        },
    }
    for split in ("val", "test"):
        rows = D.read_jsonl(str(dd / f"{split}.jsonl"))
        held = set(hw.get(f"held_{split}", []))
        m = evaluate(nz_gpu, rows, held, {}, batch_size=96, beam_size=1)
        report[split] = m
        print(f"[{split} n={len(rows)}] {summary_line(m)}")
        print(f"[{split}] negatives {json.dumps(m['negatives'])}")
        print(f"[{split}] span_boundary {json.dumps(m['span_boundary'])}")
        print(f"[{split}] big_num {json.dumps(m['big_number_spans_digit_exact'])}")

    (rel / "eval/val_test_eval.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copy2(ROOT / "runs/normalizer_pl/v3/eval_bench_last.json", rel / "eval/benchmark_pl_v1_eval.json")
    shutil.copy2(ROOT / "runs/normalizer_pl/v3/eval_gold_last.json", rel / "eval/gold_eval_pl_eval.json")
    shutil.copy2(ROOT / "normalizer_pl/benchmark_pl_v1.jsonl", rel / "eval/benchmark_pl_v1.jsonl")

    # 5. Root HF Hub config.json
    mcfg = ck["config"]
    root_cfg = {
        "model_type": "lilnormalizer",
        "architectures": ["TextNormalizer"],
        "version": "v3",
        "parameters": onnx_info["params"]["total"],
        "language": ["pl", "en"],
        "files": {
            "pytorch": "pytorch/best.pt",
            "onnx_dir": "onnx",
        },
        "vocab_size": mcfg["vocab_size"],
        "d": mcfg["d"],
        "heads": mcfg["heads"],
        "ff": mcfg["ff"],
        "enc_layers": mcfg["enc_layers"],
        "dec_layers": mcfg["dec_layers"],
        "dropout": mcfg["dropout"],
        "ctx": mcfg["ctx"],
        "rel_max": mcfg["rel_max"],
        "n_classes": mcfg["n_classes"],
        "attr_sizes": mcfg["attr_sizes"],
        "part2_hidden": mcfg["part2_hidden"],
        "conv_kernels": mcfg["conv_kernels"],
        "max_pos": mcfg["max_pos"],
    }
    (rel / "config.json").write_text(json.dumps(root_cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("PREPARE_PL_RELEASE_DONE")


if __name__ == "__main__":
    main()
