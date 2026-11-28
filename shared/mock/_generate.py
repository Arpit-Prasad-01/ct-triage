"""Generate mock fixtures (AnalysisResult JSON) that follow docs/API_CONTRACT.md.

Run:  python shared/mock/_generate.py
Used by streamlit_app (MOCK mode) and website (VITE_MOCK=1). All data is synthetic.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent
REG = json.loads((SHARED / "findings_registry.json").read_text(encoding="utf-8"))
DISC = json.loads((SHARED / "disclaimer.json").read_text(encoding="utf-8"))
BY_ID = {f["id"]: f for f in REG["findings"]}

URG = {
    "CRITICAL": {"label_en": "CRITICAL - immediate specialist review", "label_hi": "गंभीर - तुरंत विशेषज्ञ से सलाह लें"},
    "URGENT": {"label_en": "URGENT - prioritise for review", "label_hi": "ज़रूरी - प्राथमिकता से देखें"},
    "REVIEW": {"label_en": "REVIEW - radiologist review advised", "label_hi": "समीक्षा - रेडियोलॉजिस्ट से जँचवाएँ"},
    "NORMAL": {"label_en": "No positive finding detected (not a clearance)", "label_hi": "कोई सकारात्मक निष्कर्ष नहीं (यह क्लीयरेंस नहीं है)"},
}

CT_IDS = [
    "ct_ich_any", "ct_ich_epidural", "ct_ich_subdural", "ct_ich_subarachnoid",
    "ct_ich_intraparenchymal", "ct_ich_intraventricular", "ct_ich_seg",
    "ct_midline_shift", "ct_mass_effect", "ct_infarct", "ct_hydrocephalus",
    "ct_fracture", "ct_tumor", "ct_aspects_estimate",
]


def finding(fid, prob, slice_range=None, cls=None, extra=None, compartment=None, overlay=None):
    reg = BY_ID[fid]
    positive = prob is not None and prob >= 0.5
    return {
        "id": fid,
        "name_en": reg["name_en"],
        "name_hi": reg["name_hi"],
        "modality": reg["modality"],
        "compartment": compartment or reg["compartment"],
        "probability": prob,
        "positive": bool(positive),
        "status": reg["status"],
        "demo": True,
        "details": {"slice_range": slice_range, "class": cls, "extra": extra or {}},
        "has_overlay": bool(positive) if overlay is None else overlay,
    }


def ct_findings(p, sr=None, extra=None):
    extra = extra or {}
    out = []
    for fid in CT_IDS:
        if fid == "ct_aspects_estimate":
            out.append(finding(fid, None, extra={"score": None, "label": "estimate - not validated"}, overlay=False))
        else:
            pos_range = sr if (p.get(fid, 0) >= 0.5 and fid.startswith(("ct_ich", "ct_mass", "ct_midline"))) else None
            out.append(finding(fid, p.get(fid, 0.03), slice_range=pos_range, extra=extra.get(fid)))
    return out


def result(case_id, modality, findings, metrics, urgency, note, created, n_slices=30, spacing=(5.0, 0.45, 0.45)):
    total = {"preprocess": 41, "inference": 212, "metrics": 18, "note": 9}
    total["total"] = sum(total.values())
    return {
        "case_id": case_id,
        "modality": modality,
        "series": {"num_slices": n_slices, "spacing_mm": list(spacing), "source": "demo"},
        "findings": findings,
        "metrics": metrics,
        "urgency": {"level": urgency, **URG[urgency]},
        "note": {**note, "generator": "template", "schema_valid": True},
        "model_versions": {"ct_ich_cls": "demo", "ct_ich_seg": "demo", "ct_midline": "demo", "ct_multidisease": "demo"} if modality == "CT" else {"mri_tumor": "demo"},
        "latency_ms": total,
        "demo": True,
        "demo_mode": True,
        "disclaimer": DISC,
        "created_at": created,
    }


def ct_metrics(detected, subtypes, probs, vol, sr, shift_flag, shift_mm):
    return {
        "hemorrhage_detected": detected,
        "subtypes": subtypes,
        "subtype_probabilities": probs,
        "estimated_volume_cm3": vol,
        "slice_range": sr,
        "midline_shift_flag": shift_flag,
        "midline_shift_mm_estimate": shift_mm,
        "aspects_estimate": {"score": None, "label": "estimate - not validated"},
    }


cases = {}

# 1) latest subdural case, critical, midline shift
sub_probs = {"epidural": 0.03, "subdural": 0.91, "subarachnoid": 0.12, "intraparenchymal": 0.77, "intraventricular": 0.05}
cases["ct_subdural"] = result(
    "c_demo_subdural_latest", "CT",
    ct_findings({"ct_ich_any": 0.97, "ct_ich_epidural": 0.03, "ct_ich_subdural": 0.91, "ct_ich_subarachnoid": 0.12,
                 "ct_ich_intraparenchymal": 0.77, "ct_ich_intraventricular": 0.05, "ct_ich_seg": 0.93,
                 "ct_midline_shift": 0.88, "ct_mass_effect": 0.82, "ct_infarct": 0.08, "ct_hydrocephalus": 0.06,
                 "ct_fracture": 0.09, "ct_tumor": 0.04}, sr=[12, 21],
                extra={"ct_midline_shift": {"shift_mm_estimate": 6.2}, "ct_ich_seg": {"volume_cm3": 18.5}}),
    ct_metrics(True, ["Subdural", "Intraparenchymal"], sub_probs, 18.5, [12, 21], True, 6.2),
    "CRITICAL",
    {
        "en": "CRITICAL. Subdural hemorrhage with an intraparenchymal component, estimated volume 18.5 cm3 (slices 12-21). Midline shift flagged (about 6 mm, estimate) with likely mass effect. Immediate neurosurgical review advised. AI-generated draft: the treating physician must confirm on the scan.",
        "hi": "गंभीर। सबड्यूरल रक्तस्राव (साथ में इंट्रापैरेन्काइमल हिस्सा), अनुमानित आयतन 18.5 cm3 (स्लाइस 12-21)। मिडलाइन शिफ्ट का संकेत (लगभग 6 mm, अनुमान) और संभावित मास इफेक्ट। तुरंत न्यूरोसर्जिकल समीक्षा की सलाह है। यह AI द्वारा बनाया गया मसौदा है; इलाज करने वाले डॉक्टर स्कैन पर पुष्टि करें।",
        "whatsapp": "CRITICAL head CT (research prototype): subdural + intraparenchymal bleed, ~18.5 cm3, midline shift ~6 mm (estimate). Please review urgently. Not clinically validated; confirm on the scan.",
    },
    "2026-11-28T09:12:00+05:30",
)

# prior scans of the same (anonymous) patient for the Compare page
for key, cid, vol, sr, created, shift, prob_shift, urg in [
    ("ct_subdural_prior1", "c_demo_subdural_prior1", 12.3, [13, 19], "2026-11-26T10:05:00+05:30", False, 0.21, "URGENT"),
    ("ct_subdural_prior2", "c_demo_subdural_prior2", 15.8, [12, 20], "2026-11-27T10:20:00+05:30", False, 0.38, "URGENT"),
]:
    cases[key] = result(
        cid, "CT",
        ct_findings({"ct_ich_any": 0.95, "ct_ich_subdural": 0.88, "ct_ich_intraparenchymal": 0.61, "ct_ich_seg": 0.9,
                     "ct_midline_shift": prob_shift, "ct_mass_effect": 0.3}, sr=sr,
                    extra={"ct_ich_seg": {"volume_cm3": vol}}),
        ct_metrics(True, ["Subdural", "Intraparenchymal"], {**sub_probs, "subdural": 0.88, "intraparenchymal": 0.61}, vol, sr, shift, 1.8 if not shift else 6.0),
        urg,
        {
            "en": f"URGENT. Subdural hemorrhage, estimated volume {vol} cm3 (slices {sr[0]}-{sr[1]}). No midline shift flagged. Prioritise for review. AI-generated draft: confirm on the scan.",
            "hi": f"ज़रूरी। सबड्यूरल रक्तस्राव, अनुमानित आयतन {vol} cm3 (स्लाइस {sr[0]}-{sr[1]})। मिडलाइन शिफ्ट का संकेत नहीं। प्राथमिकता से समीक्षा करें। यह AI का मसौदा है; स्कैन पर पुष्टि करें।",
            "whatsapp": f"URGENT head CT (research prototype): subdural bleed ~{vol} cm3, no midline shift flagged. Please review. Not clinically validated.",
        },
        created,
    )

# 2) normal
cases["ct_normal"] = result(
    "c_demo_normal", "CT",
    ct_findings({"ct_ich_any": 0.02, "ct_ich_seg": 0.01}),
    ct_metrics(False, [], {k: 0.02 for k in sub_probs}, 0.0, None, False, 0.9),
    "NORMAL",
    {
        "en": "No positive finding detected by the models on this series. This is not a clearance: a negative result does not rule out disease. Radiologist review is still required.",
        "hi": "इस सीरीज़ में मॉडल को कोई सकारात्मक निष्कर्ष नहीं मिला। यह क्लीयरेंस नहीं है: नकारात्मक परिणाम का मतलब बीमारी न होना नहीं है। रेडियोलॉजिस्ट की समीक्षा अब भी ज़रूरी है।",
        "whatsapp": "Head CT (research prototype): no positive finding detected. This is not a clearance; radiologist review still needed.",
    },
    "2026-11-28T08:40:00+05:30", n_slices=28,
)

# 3) multi-finding: bleed + fracture + hydrocephalus
cases["ct_multi"] = result(
    "c_demo_multi", "CT",
    ct_findings({"ct_ich_any": 0.84, "ct_ich_subarachnoid": 0.79, "ct_ich_intraventricular": 0.66, "ct_ich_subdural": 0.1,
                 "ct_ich_seg": 0.81, "ct_midline_shift": 0.21, "ct_mass_effect": 0.31, "ct_fracture": 0.86,
                 "ct_hydrocephalus": 0.73, "ct_infarct": 0.07, "ct_tumor": 0.05}, sr=[8, 16],
                extra={"ct_ich_seg": {"volume_cm3": 9.4}}),
    ct_metrics(True, ["Subarachnoid", "Intraventricular"],
               {"epidural": 0.04, "subdural": 0.1, "subarachnoid": 0.79, "intraparenchymal": 0.09, "intraventricular": 0.66},
               9.4, [8, 16], False, 2.1),
    "URGENT",
    {
        "en": "URGENT. Subarachnoid and intraventricular hemorrhage, estimated volume 9.4 cm3 (slices 8-16), with a possible skull fracture and signs suggesting hydrocephalus (screening-level models). No midline shift flagged. Prioritise for specialist review. AI-generated draft: confirm on the scan.",
        "hi": "ज़रूरी। सबअरैक्नॉइड और इंट्रावेंट्रिकुलर रक्तस्राव, अनुमानित आयतन 9.4 cm3 (स्लाइस 8-16); साथ में खोपड़ी के संभावित फ्रैक्चर और हाइड्रोसेफेलस के संकेत (स्क्रीनिंग-स्तर के मॉडल)। मिडलाइन शिफ्ट का संकेत नहीं। विशेषज्ञ से प्राथमिकता पर समीक्षा करें। यह AI का मसौदा है; स्कैन पर पुष्टि करें।",
        "whatsapp": "URGENT head CT (research prototype): SAH + IVH ~9.4 cm3, possible skull fracture, possible hydrocephalus (screening-level). No midline shift flagged. Please review. Not clinically validated.",
    },
    "2026-11-28T09:45:00+05:30", n_slices=32,
)

# 4) MRI tumor, meningioma example (single 2D T1c image)
mri_f = [
    finding("mri_tumor", 0.88, cls="meningioma", compartment="extra_axial",
            extra={"class_probabilities": {"glioma": 0.07, "meningioma": 0.88, "pituitary": 0.03, "no_tumor": 0.02}}),
    finding("mri_dementia_stage", 0.0, extra={"class_probabilities": {"non_demented": 0.7, "very_mild": 0.2, "mild": 0.09, "moderate": 0.01}}, overlay=False),
]
mri_f[1]["probability"] = 0.3
mri_f[1]["positive"] = False
cases["mri_tumor"] = result(
    "c_demo_mri_tumor", "MRI", mri_f,
    {"hemorrhage_detected": None, "subtypes": [], "subtype_probabilities": {}, "estimated_volume_cm3": None,
     "slice_range": None, "midline_shift_flag": None, "midline_shift_mm_estimate": None,
     "aspects_estimate": {"score": None, "label": "not applicable to MRI"},
     "mri_tumor_class": "meningioma"},
    "REVIEW",
    {
        "en": "REVIEW. Possible meningioma (extra-axial) on this T1 contrast-enhanced MRI image, model confidence 0.88. This is an assistive, non-emergency result from a screening-level model. Radiologist review advised. AI-generated draft: confirm on the scan.",
        "hi": "समीक्षा। इस T1 कॉन्ट्रास्ट MRI इमेज में संभावित मेनिन्जियोमा (बाहरी स्थान), मॉडल का भरोसा 0.88। यह स्क्रीनिंग-स्तर के मॉडल का सहायक, गैर-आपातकालीन परिणाम है। रेडियोलॉजिस्ट से जँचवाएँ। यह AI का मसौदा है; स्कैन पर पुष्टि करें।",
        "whatsapp": "MRI (research prototype): possible meningioma, confidence 0.88, screening-level model. Radiologist review advised. Not clinically validated.",
    },
    "2026-11-28T10:05:00+05:30", n_slices=1, spacing=(None, None, None),
)
cases["mri_tumor"]["series"]["spacing_mm"] = [None, None, None]

for name, data in cases.items():
    (HERE / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

PATIENTS = {
    "ct_subdural_prior1": "P-001", "ct_subdural_prior2": "P-001", "ct_subdural": "P-001",
    "ct_multi": "P-002", "ct_normal": "P-003", "mri_tumor": "P-004",
}
work = []
for name, data in cases.items():
    m = data["metrics"]
    top = [f for f in data["findings"] if f["positive"] and f["id"] not in ("ct_ich_seg",)]
    headline = ", ".join(f["name_en"] for f in top[:3]) or "No positive finding"
    work.append({
        "case_id": data["case_id"], "fixture": name, "patient_ref": PATIENTS[name], "modality": data["modality"],
        "urgency": data["urgency"], "headline": headline,
        "estimated_volume_cm3": m.get("estimated_volume_cm3"), "num_slices": data["series"]["num_slices"],
        "created_at": data["created_at"], "demo_mode": True,
    })
(HERE / "worklist.json").write_text(json.dumps({"demo": True, "cases": work}, ensure_ascii=False, indent=2), encoding="utf-8")
print("wrote", len(cases), "cases + worklist")
