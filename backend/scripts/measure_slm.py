"""Measure bounded local-SLM gate acceptance without weakening offline behavior.
Default mode is offline: fallback reasons are measured, but generation timing is
NOT RUN because no model call occurs.
"""
from __future__ import annotations
import argparse
import json
import os
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from types import SimpleNamespace
from app.pipeline.slm import generate_note
from app.schemas import Metrics, Urgency


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=10)
    parser.add_argument("--enable-network", action="store_true", help="allow localhost Ollama calls")
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--model", default=os.getenv("SLM_MODEL", "qwen2.5:3b"))
    parser.add_argument("--host", default=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"))
    args = parser.parse_args()
    settings = SimpleNamespace(
        slm_enabled=True, offline=not args.enable_network,
        ollama_host=args.host, slm_model=args.model,
        slm_timeout_seconds=args.timeout,
    )
    metrics = Metrics(estimated_volume_cm3=2.5)
    urgency = Urgency(level="routine", label_en="routine", label_hi="routine")
    accepted = 0
    reasons = {}
    elapsed = []
    for _ in range(max(args.iterations, 1)):
        telemetry = {}
        started = time.perf_counter()
        note = generate_note([], metrics, urgency, settings, telemetry)
        if args.enable_network:
            elapsed.append((time.perf_counter() - started) * 1000)
        reason = telemetry.get("fallback_reason", "unknown")
        if reason == "accepted_bounded_gate":
            accepted += 1
        else:
            reasons[reason] = reasons.get(reason, 0) + 1
    result = {
        "attempts": max(args.iterations, 1),
        "bounded_gate_acceptance_rate": accepted / max(args.iterations, 1),
        "fallback_reasons": reasons,
        "model": args.model,
        "host": args.host,
        "status": "MEASURED_OPTIONAL_LOCAL_SLM" if args.enable_network else "MEASURED_OFFLINE_FALLBACK_ONLY",
        "generation_time_ms": {
            "mean": sum(elapsed) / len(elapsed),
            "min": min(elapsed), "max": max(elapsed),
        } if elapsed else "NOT RUN (offline; no model call)",
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
