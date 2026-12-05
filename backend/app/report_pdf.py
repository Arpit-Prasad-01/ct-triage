from fpdf import FPDF


def generate_report(result: dict) -> bytes:
    pdf = FPDF("P", "mm", "A4")
    pdf.set_margins(18, 15, 18)
    pdf.set_auto_page_break(True, 18)
    pdf.add_page()

    series = result.get("series") or {}
    metrics = result.get("metrics") or {}
    urgency = result.get("urgency") or {}
    note = result.get("note") or {}
    findings = result.get("findings") or []

    demo = bool(
        result.get("demo_mode")
        or result.get("demo")
        or series.get("source") == "demo"
    )

    def line(text, size=10, bold=False, align="L"):
        text = str(text).encode(
            "latin-1", errors="replace"
        ).decode("latin-1")

        pdf.set_font(
            "Helvetica", "B" if bold else "", size
        )

        pdf.multi_cell(
            pdf.epw, 5.5, text,
            align=align,
            new_x="LMARGIN",
            new_y="NEXT"
        )

    def section(title):
        pdf.ln(3)
        pdf.set_text_color(25, 48, 78)
        line(title, 11, True)
        pdf.set_draw_color(180, 190, 200)
        pdf.line(
            pdf.l_margin, pdf.get_y(),
            pdf.w - pdf.r_margin, pdf.get_y()
        )
        pdf.ln(2)
        pdf.set_text_color(25, 25, 25)

    pdf.set_title("Brain Imaging Report")
    pdf.set_author("Tensor Team-125")

    pdf.set_text_color(25, 48, 78)
    line("CT-TRIAGE AI", 23, True, "C")
    line("AI-ASSISTED RADIOLOGY REPORT", 12, True, "C")
    line("Tensor Team-125 | GLA University", 10, False, "C")

    pdf.ln(3)

    modality = result.get("modality", "CT")
    line(f"{modality} BRAIN REPORT", 16, True, "C")

    pdf.set_text_color(170, 30, 30)

    if demo:
        line("DEMONSTRATION CASE - SIMULATED DATA", 10, True, "C")

    line("AI DRAFT - NOT FOR CLINICAL USE", 10, True, "C")
    pdf.set_text_color(25, 25, 25)

    section("STUDY INFORMATION")

    line("Case ID: " + str(result.get("case_id", "Unknown")))
    line("Patient name: Not provided")
    line("Age / Sex: Not provided")
    line("Analysis date: " + str(result.get("created_at") or "Unknown"))
    line("Modality: " + str(modality))
    line("Image slices: " + str(series.get("num_slices", "Unknown")))

    section("CLINICAL HISTORY")
    line("Clinical history not provided.")

    section("TECHNIQUE")
    line(
        f"AI-assisted analysis of {modality} brain images. "
        "Acquisition protocol and contrast details "
        "have not been independently verified."
    )

    section("FINDINGS")

    positive = []

    for finding in findings:
        if finding.get("positive") is not True:
            continue

        if not demo and (
            finding.get("demo")
            or finding.get("status") == "demo-only"
        ):
            continue

        name = finding.get("name_en", "Unknown finding")

        if finding.get("id") == "ct_ich_seg":
            continue


        positive.append(name)

        prefix = "Simulated finding" if demo else "AI flagged"
        line(f"- {prefix}: {name}.")

    if not positive:
        line(
            "No specific positive finding reported by the "
            "available AI screening modules. This does not "
            "exclude pathology."
        )

    volume = metrics.get("estimated_volume_cm3")
    shift = metrics.get("midline_shift_mm_estimate")

    if volume is not None:
        suffix = " (simulated)" if demo else " (experimental)"
        line(f"Estimated hemorrhage volume: {volume} cm3{suffix}.")

    if shift is not None:
        suffix = " (simulated)" if demo else " (experimental)"
        line(f"Estimated midline shift: {shift} mm{suffix}.")

    section("IMPRESSION")

    if positive:
        for i, name in enumerate(positive, 1):
            line(f"{i}. AI-suspected {name.lower()}.")
    else:
        line("No definitive diagnostic impression established.")

    section("PRIORITY AND RECOMMENDATION")

    priority = urgency.get("level", "UNKNOWN")

    pdf.set_text_color(170, 30, 30)
    line(
        "AI priority: " + str(priority)
        + (" (simulated)" if demo else ""),
        11, True
    )
    pdf.set_text_color(25, 25, 25)

    line(
        "Independent specialist review of the original "
        "images and clinical correlation are required."
    )

    section("ANALYSIS LIMITATIONS")
    for warning in result.get("warnings") or []:
        line("- " + str(warning))
    line("AI screening results require independent verification.")

    section("REPORTING STATUS")
    line("AI-generated draft - pending radiologist verification.")
    line("Radiologist approval: Not available.")

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)

    pdf.multi_cell(
        pdf.epw, 4,
        "Research prototype only. Not clinically validated. "
        "Not an official medical diagnosis. Negative AI "
        "findings do not exclude disease.",
        new_x="LMARGIN", new_y="NEXT"
    )

    return bytes(pdf.output())
