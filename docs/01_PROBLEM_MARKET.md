# 01 - Problem, Market aur Gap

## Problem (simple)
ER me accident / stroke / behoshi ke mareez ka pehle **head CT** hota hai. Doctor ko dekhna hota hai dimag me khoon (ICH) ya aur koi dikkat hai ya nahi. Bleed me minutes matter karte hain.
- Synopsis ke sources ke hisaab se ICH stroke ka doosra sabse common type hai; 30-din mortality ~40-50%; lagbhag aadhi mauten pehle do din me.
- Synopsis (ref. 18) ke hisaab se India me ~20,000-22,000 radiologists, yaani ~1 per 100,000 log.
- Chhote shehron aur raat me radiologist nahi hota; report me ghante lagte hain.
- Cloud AI tools mehenge ho sakte hain aur data bahar bhejna padta hai (privacy + internet dependency).

**Problem statement (1 line):** Chhote hospitals ke liye sasta, offline, privacy-first AI tool jo head CT (aur MRI) se brain findings turant pakde, numbers nikaale aur doctor ke liye ready note bana de, taaki bina radiologist ke bhi ER doctor jaldi action le sake.

## Tool ka role
Decision support. Final decision doctor ka. "AI vs koi nahi (raat ko)" ka comparison; "AI vs radiologist" nahi. Output ko "findings + triage alert" kaho, "diagnosis" nahi.

## Market: pehle se kya hai (sources ke hisaab se)
| Solution | Kya karta hai | Hamare liye matlab |
|---|---|---|
| Aidoc | ICH triage; Jan 2026 me FDA clearance foundation-model (CARE) multi-condition triage ke liye (11 naye + 3 purane indications) | Bada enterprise/cloud player |
| Qure.ai qER | Indian company; bleeds + subtypes, infarct, mass effect, midline shift, fracture; CE IIb; FDA sirf bleeds; vendor claims 97% sensitivity (marketing); Indian hospitals me deployed | Sabse nazdeeki competitor |
| Annalise Enterprise CTB (Harrison.ai) | Head CT: 4 findings FDA 510(k); 1,000+ sites | Triage/prioritisation |
| Viz.ai, RapidAI, Avicenna CINA-ICH, Brainomix e-ASPECTS | Synopsis ke sources: ICH detection/quantification/midline (Viz), detection (Rapid), 5 subtypes (Avicenna), ASPECTS (Brainomix) | Alag-alag functions |
| NICE (UK) review | qER, Aidoc, e-ASPECTS, Icobrain, Zebra cover; accuracy/outcome evidence ki kami | Hum bhi honest numbers dein |

Real-world Aidoc study (UAB): radiologists akele AI se behtar nikle; turnaround time improve nahi hua -> "AI se time bachega" claim sirf evidence ke saath.

## Hamara gap / differentiators (honest)
1. **Offline + free/open-source + CPU** (bade tools ki pricing public nahi, cloud/enterprise).
2. **Explainable** (CAM heatmap) + confidence + "radiologist review zaroori" flag.
3. **Hindi + English** note, WhatsApp-style short alert.
4. **Indian data par external validation** (CQ500).
5. **CT + MRI, compartment-wise coverage** ek platform me; **priority worklist**.
6. SLM-drafted note ko novelty mat bolo (template se bhi ban jata hai); asli value workflow + offline privacy.

## Regulatory note
CDSCO medical device software guidance ke hisaab se AI image-analysis software medical device ho sakta hai: intended use, dataset documentation, India me validation, bias/hallucination monitoring chahiye. Hamara project **research prototype** hai; clinical use ke liye nahi. Report me clearly likho.

## Sources
NICE MIB207; qure.ai/product/qer; hlth.com Aidoc CARE (Jan 2026); harrison.ai Annalise FDA 510(k); radiologybusiness.com UAB Aidoc study; nishithdesai.com CDSCO guidance summary. Poori list: `docs/12_SOURCES.md`.
