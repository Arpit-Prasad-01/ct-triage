"""Validate shared/mock/*.json against the AnalysisResult contract. Run: python shared/mock/validate_mocks.py"""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
reg = json.loads((H.parent / "findings_registry.json").read_text(encoding="utf-8"))
ids = {f["id"] for f in reg["findings"]}
comps = {c["id"] for c in reg["compartments"]}
TOP = ["case_id","modality","series","findings","metrics","urgency","note","model_versions","latency_ms","demo_mode","disclaimer","created_at"]
FK = ["id","name_en","name_hi","modality","compartment","probability","positive","status","demo","details","has_overlay"]
errs = []
for p in sorted(H.glob("*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    if p.name == "worklist.json":
        if not d.get("demo") or not d["cases"]: errs.append(f"{p.name}: bad")
        continue
    for k in TOP:
        if k not in d: errs.append(f"{p.name}: missing {k}")
    if d.get("demo") is not True or d.get("demo_mode") is not True: errs.append(f"{p.name}: demo flags")
    if d["urgency"]["level"] not in ("CRITICAL","URGENT","REVIEW","NORMAL"): errs.append(f"{p.name}: urgency")
    for k in ("en","hi","whatsapp","generator","schema_valid"):
        if k not in d["note"]: errs.append(f"{p.name}: note.{k}")
    for f in d["findings"]:
        for k in FK:
            if k not in f: errs.append(f"{p.name}:{f.get('id')} missing {k}")
        if f["id"] not in ids: errs.append(f"{p.name}: unknown id {f['id']}")
        if f["compartment"] not in comps: errs.append(f"{p.name}: bad compartment")
    print("ok" if not errs else "..", p.name)
if errs: print("\n".join(errs)); sys.exit(1)
print("all valid")
