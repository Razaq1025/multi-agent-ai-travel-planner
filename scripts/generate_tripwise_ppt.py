import os
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

DARK_RED = RGBColor(139, 0, 0)       # #8B0000
DARK_NAVY = RGBColor(0, 33, 71)      # #002147
BLACK = RGBColor(0, 0, 0)
WHITE = RGBColor(255, 255, 255)
LIGHT_BG = RGBColor(248, 250, 252)


def add_frame_and_header(slide, title_text: str, slide_num: int):
    # Thin black rounded outer border
    border = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.35), Inches(0.3), Inches(12.633), Inches(6.9)
    )
    border.adjustments[0] = 0.02
    border.fill.solid()
    border.fill.fore_color.rgb = WHITE
    border.line.color.rgb = BLACK
    border.line.width = Pt(1.0)

    # Main Heading (28 pt Bold Dark Red Times New Roman)
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.45), Inches(12.1), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = title_text
    run.font.name = "Times New Roman"
    run.font.size = Pt(28)
    run.font.bold = True
    run.font.color.rgb = DARK_RED

    # Divider line under header
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.12), Inches(12.13), Inches(0.02)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = DARK_NAVY
    line.line.fill.background()

    # Bottom-right slide number
    num_box = slide.shapes.add_textbox(Inches(12.0), Inches(6.8), Inches(0.8), Inches(0.35))
    np = num_box.text_frame.paragraphs[0]
    np.alignment = PP_ALIGN.RIGHT
    nrun = np.add_run()
    nrun.text = str(slide_num)
    nrun.font.name = "Times New Roman"
    nrun.font.size = Pt(14)
    nrun.font.color.rgb = BLACK


def add_bullets(slide, items, top=1.3, font_size=21):
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(top), Inches(12.0), Inches(5.4))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, (subhead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        if subhead:
            r1 = p.add_run()
            r1.text = f"• {subhead}: "
            r1.font.name = "Times New Roman"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = DARK_NAVY
        r2 = p.add_run()
        r2.text = body if subhead else f"• {body}"
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = BLACK


def build_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Slide 1: Title Slide
    s1 = prs.slides.add_slide(blank_layout)
    border = s1.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.35), Inches(0.3), Inches(12.633), Inches(6.9)
    )
    border.adjustments[0] = 0.02
    border.fill.solid()
    border.fill.fore_color.rgb = WHITE
    border.line.color.rgb = BLACK
    border.line.width = Pt(1.2)

    tb1 = s1.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(11.73), Inches(5.8))
    tf1 = tb1.text_frame
    tf1.word_wrap = True
    lines = [
        ("GAYATRI VIDYA PARISHAD COLLEGE OF ENGINEERING (AUTONOMOUS)", 22, True, DARK_NAVY),
        ("Department of Computer Science and Engineering (AI & ML)", 20, True, BLACK),
        ("\nTRIPWISE: Travel Resilience, Intelligent Preference Negotiation and Adaptive Scheduling Engine", 28, True, DARK_RED),
        ("(Research Extension of Multi-Agent AI-Based Personalized Travel Planner)", 20, True, DARK_NAVY),
        ("\nTeam Devsphere", 22, True, DARK_RED),
        ("K. Snehalatha (323103382022)  |  K. Sirisha (323103382025)\nS. Seshagiri (323103382051)  |  Sk. Abdul Razaq (323103382052)", 20, False, BLACK),
        ("\nUnder the Guidance of: Ms. T. Sai Sindhuja, Assistant Professor, Dept. of CSE (AI & ML)", 20, True, DARK_NAVY),
    ]
    for i, (txt, sz, is_b, col) in enumerate(lines):
        p = tf1.paragraphs[0] if i == 0 else tf1.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = txt
        r.font.name = "Times New Roman"
        r.font.size = Pt(sz)
        r.font.bold = is_b
        r.font.color.rgb = col

    # Slide 2: Abstract
    s2 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s2, "Abstract", 2)
    tb2 = s2.shapes.add_textbox(Inches(0.65), Inches(1.35), Inches(12.0), Inches(5.2))
    tf2 = tb2.text_frame
    tf2.word_wrap = True
    p2 = tf2.paragraphs[0]
    p2.line_spacing = 1.25
    r2 = p2.add_run()
    r2.text = (
        "Automated travel itinerary planners powered by Large Language Models (LLMs) frequently exhibit budget "
        "hallucinations, single-user preference bias that ignores minority constraints in group travel, and brittle "
        "stateless regeneration when mid-trip disruptions occur. This project presents TRIPWISE (Travel Resilience, "
        "Intelligent Preference Negotiation and Adaptive Scheduling Engine), a hybrid neuro-symbolic multi-agent "
        "architecture orchestrated via LangGraph and Google OR-Tools with a FastAPI and React + Tailwind CSS interface. "
        "TRIPWISE introduces three formal algorithmic contributions: (1) a veto-enforced Utilitarian–Nash Group "
        "Preference Negotiation mechanism evaluated via Jain's Fairness Index; (2) a Deterministic Three-Point "
        "Uncertainty Budget Engine modeling category price volatility and protecting an emergency reserve; and (3) a "
        "Minimal-Change Disruption Recovery solver that repairs invalidated stops while maximizing the Itinerary "
        "Preservation Rate (IPR). Evaluated across four reproducible multi-traveler scenarios, TRIPWISE reduces budget "
        "violation rates from 75.0% (Single-Prompt LLM) to 0.0%, achieves 100.0% constraint satisfaction and 0.992 "
        "Jain's Fairness, and preserves 79.2% of accepted itinerary commitments under simulated disruptions."
    )
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(21)
    r2.font.color.rgb = BLACK

    # Slide 3: Sub-Domain and Its Challenges
    s3 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s3, "Sub-Domain and Its Challenges", 3)
    add_bullets(s3, [
        ("Sub-Domain", "Neuro-Symbolic Multi-Agent AI, Group Recommender Systems (GRS), and Combinatorial Optimization in Tourism Informatics."),
        ("Minority Veto Violations", "Aggregating group interests by simple averaging lets majority preferences dominate and violates hard individual vetoes (phobias, mobility, diet)."),
        ("Point-Estimate Budget Fragility", "LLMs hallucinate multi-category arithmetic, while static point budgets fail under dynamic transport surges and seasonal variance."),
        ("Destructive Stateless Re-planning", "Weather shocks or attraction closures cause standard LLM pipelines to regenerate entire schedules, discarding user-approved stops."),
        ("Spatial Zig-Zagging", "Unconstrained text generation orders attractions poorly, increasing intra-day travel distance and traveler fatigue."),
    ])

    # Slide 4: Motivation & Research Gap
    s4 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s4, "Motivation of Work & Research Gap", 4)
    add_bullets(s4, [
        ("Practical Motivation", "Commercial OTAs fragment bookings without holistic scheduling, while single-prompt LLM planners lack mathematical safety guarantees."),
        ("Gap 1 — Fairness vs. Utility", "Combining hard veto filtering with Utilitarian–Nash consensus scoring and Jain's Fairness Index prevents minority dissatisfaction."),
        ("Gap 2 — Uncertainty-Aware Budgeting", "Replacing fragile single-point estimates with deterministic three-point cost intervals [C_min, C_exp, C_max] protects emergency reserves."),
        ("Gap 3 — Minimal-Change Repair", "Framing disruption handling as constrained edit-distance repair paired with OR-Tools routing preserves confirmed commitments."),
    ])

    # Slide 5: Methodology & Tech Stack
    s5 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s5, "Methodology & Technology Stack", 5)
    add_bullets(s5, [
        ("Neuro-Symbolic Decoupling", "Separates neural semantic synthesis (Google Gemini + Pydantic schemas) from deterministic financial arithmetic and OR-Tools routing."),
        ("Orchestration Engine", "Typed 9-node LangGraph StateGraph with conditional review-driven replanning loops."),
        ("Optimization & Math", "Google OR-Tools (PATH_CHEAPEST_ARC open-TSP), Haversine distance matrix, Jain's Fairness Index, and Interval Arithmetic."),
        ("Full-Stack Delivery", "FastAPI REST backend (/api/plan, /api/recover, /api/trips), SQLite persistence, React 18 + Tailwind CSS UI, and pytest suite (8/8 passed)."),
    ])

    # Slide 6: 9-Node LangGraph Flowchart
    s6 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s6, "9-Node LangGraph System Workflow", 6)
    nodes = [
        ("1. Budget Engine", "Deterministic 5-category split"),
        ("2. Destination Agent", "Target & alternative validation"),
        ("3. Group Negotiator", "Vetoes & Jain's Fairness"),
        ("4. Weather Agent", "Forecast & indoor backups"),
        ("5. Transport Agent", "Intercity mode selection"),
        ("6. Stay Agent", "Tier-matched lodging"),
        ("7. Itinerary Agent", "Zone-clustered schedule"),
        ("8. OR-Tools TSP", "Intra-day path minimization"),
        ("9. Review & Uncertainty", "Audit & [Min, Exp, Max] risk"),
    ]
    for idx, (ntitle, ndesc) in enumerate(nodes):
        col = idx % 3
        row = idx // 3
        left = Inches(0.65 + col * 4.1)
        top = Inches(1.45 + row * 1.75)
        box = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, Inches(3.75), Inches(1.35))
        box.adjustments[0] = 0.08
        box.fill.solid()
        box.fill.fore_color.rgb = LIGHT_BG
        box.line.color.rgb = BLACK
        box.line.width = Pt(1.0)
        tf = box.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.alignment = PP_ALIGN.CENTER
        r1 = p1.add_run()
        r1.text = ntitle
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(18)
        r1.font.bold = True
        r1.font.color.rgb = DARK_NAVY
        p2 = tf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = ndesc
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(15)
        r2.font.color.rgb = BLACK

    # Slide 7: Mathematical Models
    s7 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s7, "TRIPWISE Formal Mathematical Models", 7)
    add_bullets(s7, [
        ("Group Consensus (Utilitarian–Nash)", "G(a_j) = α Σ w_i u_{i,j} + (1 - α) min_i u_{i,j} (α = 0.6), subject to Admissible(a_j) ⇔ tags(a_j) ∩ V_i = ∅ for all travelers."),
        ("Jain's Fairness Index", "J(S_1, ..., S_m) = (Σ S_i)^2 / (m Σ S_i^2) ∈ [1/m, 1], quantifying equity across traveler satisfaction scores S_i."),
        ("Three-Point Cost Envelope", "C_k^min = C_k^exp (1 - δ_k^-), C_k^max = C_k^exp (1 + δ_k^+), isolating a 5% emergency reserve to classify LOW / MODERATE / HIGH risk."),
        ("Minimal-Change Recovery", "min λ_1 EditDistance(X, X') + λ_2 max(0, Cost(X') - B_spendable) preserving X_locked ∪ X_intact; IPR = (|X ∩ X'| / |X|) × 100%."),
    ], font_size=20)

    # Slide 8: Experimental Benchmark Table
    s8 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s8, "Experimental Evaluation & Benchmark Results", 8)
    headers = [
        "Architecture", "Group Sat.", "Jain's J", "Budget Viol.",
        "Budget Err.", "Recovery", "Mean IPR", "Constraint Sat.", "Latency"
    ]
    rows_data = [
        ["Single-Prompt LLM", "0.477", "0.996", "75.0%", "10.6%", "0.0%", "0.0%", "0.0%", "42.23s"],
        ["Basic Multi-Agent", "0.628", "0.972", "0.0%", "12.4%", "0.0%", "0.0%", "75.0%", "65.48s"],
        ["TRIPWISE (Proposed)", "0.536", "0.992", "0.0%", "11.5%", "100.0%", "79.2%", "100.0%", "60.65s"],
    ]
    table_shape = s8.shapes.add_table(4, 9, Inches(0.55), Inches(1.45), Inches(12.23), Inches(2.6))
    table = table_shape.table
    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = DARK_NAVY
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h
        r.font.name = "Times New Roman"
        r.font.size = Pt(15)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows_data, start=1):
        is_prop = r_idx == 3
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = LIGHT_BG if is_prop else WHITE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = val
            r.font.name = "Times New Roman"
            r.font.size = Pt(15)
            r.font.bold = is_prop
            r.font.color.rgb = DARK_RED if (is_prop and c_idx == 0) else BLACK

    add_bullets(s8, [
        ("Zero Violations", "TRIPWISE eliminated budget violations (75.0% → 0.0%) and achieved 100.0% overall constraint satisfaction across all 4 scenarios."),
        ("Fairness vs. Utility Trade-Off", "Basic Multi-Agent achieved higher raw score (0.628) by ignoring minority vetoes; TRIPWISE enforced zero vetoes with 0.992 Jain's Fairness."),
        ("Disruption Preservation", "Recovered 100.0% of disrupted plans within spendable budget while retaining 79.2% of original itinerary stops."),
    ], top=4.3, font_size=18)

    # Slide 9: Project Status (Three Stages)
    s9 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s9, "Project Status", 9)
    add_bullets(s9, [
        ("Completed / Current", "Full 9-node LangGraph pipeline, Group Negotiator, Uncertainty Budget Engine, Minimal-Change Recovery, OR-Tools TSP, FastAPI + React/Tailwind UI, 8/8 passing pytest tests, and 4-scenario experimental benchmarks."),
        ("In Progress", "Scaling comparative experiments to longer 7–10 day multi-city itineraries and finalizing IEEE conference paper formatting."),
        ("Planned Future Work", "Integrating live dynamic rail/flight fare streaming APIs and Multi-Day Vehicle Routing with Time Windows (VRPTW)."),
    ], font_size=21)

    # Slide 10: Conclusion
    s10 = prs.slides.add_slide(blank_layout)
    add_frame_and_header(s10, "Conclusion", 10)
    add_bullets(s10, [
        ("Hybrid Neuro-Symbolic Design", "Combining LangGraph multi-agent orchestration with deterministic financial interval arithmetic and Google OR-Tools eliminates LLM budget hallucinations."),
        ("Equitable Group Scheduling", "Veto-enforced Utilitarian–Nash negotiation achieves 0.992 Jain's Fairness and 100.0% constraint compliance for multi-traveler groups."),
        ("Resilient Adaptation", "Minimal-change disruption recovery maintains 100.0% budget feasibility under mid-trip shocks while preserving 79.2% of accepted itinerary commitments."),
    ], font_size=21)

    os.makedirs("docs", exist_ok=True)
    out_path = os.path.join("docs", "TRIPWISE_Team_Devsphere_Review.pptx")
    prs.save(out_path)
    print(f"Saved presentation to {out_path}")


if __name__ == "__main__":
    build_presentation()