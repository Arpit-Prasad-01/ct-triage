"""
benchmark_latency.py - CPU latency of the ONNX models, FP32 vs INT8.  Team Tensor, P1

Measures model inference only (no DICOM read, no windowing, no resize).
Series sizes: 30 slices (synopsis target < 500 ms) and 200 slices (realistic long series).
INT8 here is built with random calibration data, so it is for LATENCY ONLY.
Its accuracy is NOT checked by this script - do not call it validated.

Run from repo root:  python ml/benchmark_latency.py
Needs: pip install onnxruntime onnx
"""
import argparse
import json
import os
import platform
import statistics
import subprocess
import time

import numpy as np
import onnxruntime as ort

MODELS = ["ct_ich_cls", "ct_multidisease", "mri_tumor"]


def cpu_name():
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Processor).Name"],
            capture_output=True, text=True, timeout=20).stdout.strip()
        if out:
            return out
    except Exception:
        pass
    return platform.processor() or "unknown"


def input_info(sess, default_size):
    inp = sess.get_inputs()[0]
    shape = inp.shape
    h = shape[2] if isinstance(shape[2], int) else default_size
    w = shape[3] if isinstance(shape[3], int) else default_size
    fixed_batch = isinstance(shape[0], int)
    return inp.name, h, w, fixed_batch, (shape[0] if fixed_batch else None)


def make_int8(fp32_path, int8_path, default_size, n_calib=32):
    from onnxruntime.quantization import (CalibrationDataReader, QuantFormat,
                                          QuantType, quantize_static)
    sess = ort.InferenceSession(fp32_path, providers=["CPUExecutionProvider"])
    name, h, w, _, _ = input_info(sess, default_size)

    class Reader(CalibrationDataReader):
        def __init__(self):
            rng = np.random.default_rng(0)
            self.data = iter([{name: rng.uniform(-2.1, 2.6, (1, 3, h, w)).astype(np.float32)}
                              for _ in range(n_calib)])

        def get_next(self):
            return next(self.data, None)

    quantize_static(fp32_path, int8_path, Reader(),
                    quant_format=QuantFormat.QDQ,
                    activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8)


def bench(path, n_slices, runs, default_size, threads):
    so = ort.SessionOptions()
    if threads:
        so.intra_op_num_threads = threads
    sess = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
    name, h, w, fixed, fb = input_info(sess, default_size)
    rng = np.random.default_rng(0)
    x = rng.standard_normal((n_slices, 3, h, w)).astype(np.float32)

    def run_once():
        if fixed:  # model only accepts a fixed batch: go slice by slice
            for i in range(0, n_slices, fb):
                sess.run(None, {name: x[i:i + fb]})
        else:
            sess.run(None, {name: x})

    for _ in range(2):  # warm-up
        run_once()
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        run_once()
        times.append((time.perf_counter() - t0) * 1000.0)
    med = statistics.median(times)
    return {"slices": n_slices, "runs": runs, "median_ms": round(med, 1),
            "min_ms": round(min(times), 1), "max_ms": round(max(times), 1),
            "ms_per_slice": round(med / n_slices, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models-dir", default="models")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--img-size", type=int, default=224, help="used only if the model has dynamic H/W")
    ap.add_argument("--threads", type=int, default=0, help="0 = onnxruntime default (all cores)")
    ap.add_argument("--no-int8", action="store_true")
    ap.add_argument("--out", default="models/latency_table.json")
    args = ap.parse_args()

    res = {"cpu": cpu_name(), "logical_cores": os.cpu_count(), "os": platform.platform(),
           "onnxruntime": ort.__version__, "threads": args.threads or "default",
           "scope": "model inference only; no DICOM read, windowing or resize",
           "int8_note": "INT8 built with random calibration; latency only, accuracy NOT validated",
           "target_30_slices_ms": 500, "models": {}}
    print("CPU:", res["cpu"], "| logical cores:", res["logical_cores"], "| ort", ort.__version__)

    for m in MODELS:
        fp32 = os.path.join(args.models_dir, m + ".onnx")
        if not os.path.exists(fp32):
            print(f"[skip] {fp32} not found")
            continue
        entry = {"fp32_mb": round(os.path.getsize(fp32) / 1e6, 2)}
        variants = {"fp32": fp32}
        if not args.no_int8:
            int8 = os.path.join(args.models_dir, m + ".int8.onnx")
            try:
                make_int8(fp32, int8, args.img_size)
                variants["int8"] = int8
                entry["int8_mb"] = round(os.path.getsize(int8) / 1e6, 2)
            except Exception as e:
                entry["int8_error"] = f"{type(e).__name__}: {str(e)[:200]}"
                print(f"[warn] INT8 failed for {m}: {entry['int8_error']}")
        for vname, path in variants.items():
            entry[vname] = {}
            for n in (30, 200):
                runs = args.runs if n == 30 else max(3, args.runs // 2)
                try:
                    r = bench(path, n, runs, args.img_size, args.threads)
                except Exception as e:
                    r = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
                entry[vname][f"{n}_slices"] = r
                print(f"{m:<16}{vname:<6}{n:>4} slices: {r}")
        res["models"][m] = entry

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(res, f, indent=1)
    print("saved", args.out)


if __name__ == "__main__":
    main()