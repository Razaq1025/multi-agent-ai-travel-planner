# TRIPWISE: A Fairness-Aware, Uncertainty-Resilient Multi-Agent Framework for Personalized Group Travel Planning

## Abstract
Automated travel itinerary planners powered by Large Language Models (LLMs) frequently suffer from budget hallucinations, single-user preference bias that ignores minority constraints in group travel, and brittle stateless regeneration when real-world disruptions occur. In this paper, we present **TRIPWISE** (*Travel Resilience, Intelligent Preference Negotiation and Adaptive Scheduling Engine*), a hybrid neuro-symbolic multi-agent architecture orchestrated via **LangGraph** and **Google OR-Tools**. TRIPWISE introduces three formal algorithmic contributions: (1) a **Veto-Enforced Utilitarian–Nash Group Preference Negotiation** mechanism evaluated via Jain's Fairness Index; (2) a **Deterministic Three-Point Uncertainty Budget Engine** modeling category price volatility and emergency reserve protection; and (3) a **Minimal-Change Disruption Recovery** solver that repairs invalidated itinerary segments while maximizing the **Itinerary Preservation Rate (IPR)**. Empirical evaluation across four multi-traveler scenarios demonstrates that TRIPWISE reduces budget violation rates from **75.0%** (Single-Prompt LLM) to **0.0%**, achieves **100.0% constraint satisfaction** and **0.992 Jain's Fairness**, and preserves **79.2%** of accepted itinerary commitments under mid-trip disruptions.

---

## 1. Introduction & Research Gap
Commercial online travel agencies (OTAs) offer fragmented booking tools without holistic itinerary synthesis, whereas recent LLM-based travel assistants rely on monolithic prompts or unconstrained agent chains. Based on a systematic audit of Tourism Recommender Systems (TRS) and LLM planning workflows, we identify three unresolved research gaps:
1. **Unfair Group Preference Aggregation:** Concatenating group interests allows majority preferences to dominate and violates hard individual vetoes (e.g., water-sport phobias, mobility limits, or dietary restrictions).
2. **Destructive Stateless Re-planning:** When weather shocks, venue closures, or fare surges occur, standard LLM pipelines regenerate the entire itinerary from scratch—discarding user-approved commitments.
3. **Point-Estimate Financial Fragility:** Deterministic single-point cost estimates fail under dynamic transport and seasonal accommodation volatility.

---

## 2. System Architecture & Methodology

TRIPWISE decouples symbolic optimization and financial arithmetic from neural language generation across a typed **LangGraph `StateGraph`**:

### 2.1 Group Preference Negotiation & Fairness
For $m$ travelers $T = \{t_1, \dots, t_m\}$ with normalized weights $w_i$, interest vectors $\mathbf{p}_i$, and hard veto tag sets $V_i$:
1. **Hard Veto Filtering:** Candidate activity $a_j$ is admitted iff $\forall t_i \in T,\; \text{tags}(a_j) \cap V_i = \emptyset$.
2. **Utilitarian–Nash Consensus Score:**
   $$G(a_j) = \alpha \sum_{i=1}^m w_i u_{i,j} + (1 - \alpha) \min_{i} u_{i,j}, \quad \alpha = 0.6$$
3. **Equity Quantification:** Plan-level fairness across traveler satisfaction scores $S_i$ is measured using **Jain's Fairness Index**:
   $$J(S_1, \dots, S_m) = \frac{\left(\sum_{i=1}^m S_i\right)^2}{m \sum_{i=1}^m S_i^2} \in \left[\frac{1}{m}, 1\right]$$

### 2.2 Deterministic Uncertainty-Aware Budget Intelligence
To prevent LLM arithmetic hallucination, category costs $C_k^{\text{exp}}$ are bounded deterministically via volatility spreads $(\delta_k^-, \delta_k^+)$ into three-point envelopes $[C_k^{\min}, C_k^{\text{exp}}, C_k^{\max}]$ while isolating a $5\%$ emergency reserve $R_{\text{emerg}}$. Plans are classified into `LOW`, `MODERATE`, or `HIGH` overrun risk with deterministic mitigation actions.

### 2.3 Minimal-Change Disruption Recovery & OR-Tools Routing
Given ordered itinerary stops $X = X_{\text{locked}} \cup X_{\text{affected}} \cup X_{\text{intact}}$, TRIPWISE repairs only $X_{\text{affected}}$ using indoor/budget-compliant substitutes, re-solves intra-day shortest paths via **Google OR-Tools (`PATH_CHEAPEST_ARC`)**, and maximizes:
$$\text{IPR}(X, X') = \frac{|X \cap X'|}{|X|} \times 100\%$$

---

## 3. Experimental Evaluation & Results

We evaluated three architectures across four reproducible multi-traveler scenarios (`S1_Goa_Group3`, `S2_Jaipur_TightBudget`, `S3_Munnar_NatureGroup`, `S4_Pondicherry_Weekend`) subjected to simulated disruptions (*heavy rainfall*, *+20% transport price surge*, *budget reduction*, and *attraction closure*):

| Architecture | Group Satisfaction | Jain's Fairness | Budget Violation Rate (%) | Mean Budget Error (%) | Recovery Success (%) | Mean Preservation IPR (%) | Constraint Satisfaction (%) | Mean Latency (s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Single-Prompt LLM | 0.477 | 0.996 | 75.0% | 10.6% | 0.0% | 0.0% | 0.0% | 42.23s |
| Basic Multi-Agent | 0.628 | 0.972 | 0.0% | 12.4% | 0.0% | 0.0% | 75.0% | 65.48s |
| **TRIPWISE Multi-Agent (Proposed)** | **0.536** | **0.992** | **0.0%** | **11.5%** | **100.0%** | **79.2%** | **100.0%** | **60.65s** |

### Key Findings
- **Elimination of Budget & Veto Violations:** Single-Prompt LLM violated budget ceilings in **75.0%** of scenarios (`0.0%` constraint satisfaction). Basic Multi-Agent enforced budget ceilings (`0.0%` violations) but violated hard traveler vetoes on `S1_Goa_Group3` (`75.0%` constraint satisfaction). TRIPWISE achieved **100.0% constraint satisfaction**.
- **Utilitarian–Fairness Trade-Off:** Basic Multi-Agent achieved slightly higher raw utilitarian score (`0.628`) by scheduling vetoed adventure activities, whereas TRIPWISE prioritized hard veto protection and equity (`0.992` Jain's Fairness).
- **High Itinerary Preservation Under Shocks:** TRIPWISE recovered **100.0%** of disrupted itineraries within spendable budget while retaining **79.2%** of original stops.

---

## 4. Conclusion & Future Work
TRIPWISE demonstrates that combining LangGraph multi-agent orchestration with deterministic financial interval modeling, fairness-aware group negotiation, and OR-Tools combinatorial routing overcomes key reliability limitations of standalone LLM travel planners. Future work includes integrating live dynamic fare streaming APIs and multi-day vehicle routing with time windows (VRPTW).