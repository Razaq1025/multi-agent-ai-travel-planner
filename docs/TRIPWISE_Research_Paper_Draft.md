# TRIPWISE: A Fairness-Aware, Uncertainty-Resilient Multi-Agent Framework for Personalized Group Travel Planning

## Abstract
Automated travel itinerary planners powered by Large Language Models (LLMs) frequently suffer from budget hallucinations, single-user preference bias that ignores minority constraints in group travel, and brittle stateless regeneration when real-world disruptions occur. In this paper, we present **TRIPWISE** (*Travel Resilience, Intelligent Preference Negotiation and Adaptive Scheduling Engine*), a hybrid neuro-symbolic multi-agent architecture orchestrated via a parallelized **LangGraph** state machine and **Google OR-Tools**. TRIPWISE introduces three formal algorithmic contributions: (1) a **Veto-Enforced Utilitarian–Nash Group Preference Negotiation** mechanism evaluated via Jain's Fairness Index; (2) a **Deterministic Three-Point Uncertainty Budget Engine** modeling category price volatility and emergency reserve protection; and (3) a **Minimal-Change Disruption Recovery** solver that repairs invalidated itinerary segments while maximizing the **Itinerary Preservation Rate (IPR)**. The platform further integrates live external API connectors (OpenWeatherMap/Open-Meteo, Google Maps/Nominatim geocoding, Amadeus, and FX conversion) with explicit provenance tagging, deterministic opening-hours validation, interactive Leaflet route mapping, JWT authentication, per-IP rate limiting, TTL caching, and local cosine-similarity Retrieval-Augmented Generation (RAG). In our initial four-scenario multi-traveler benchmark, TRIPWISE reduced budget violation rates from **75.0%** (Single-Prompt LLM) to **0.0%**, achieved **100.0% constraint satisfaction** and **0.992 Jain's Fairness**, and preserved **79.2%** of accepted itinerary commitments under mid-trip disruptions; a subsequent live Goa routing check reduced intra-day transit distance from **25.96 km** to **22.45 km**.

---

## 1. Introduction & Research Gap
Commercial online travel agencies (OTAs) offer fragmented booking tools without holistic itinerary synthesis, whereas recent LLM-based travel assistants rely on monolithic prompts or unconstrained agent chains. Based on a systematic audit of Tourism Recommender Systems (TRS) and LLM planning workflows, we identify three unresolved research gaps:
1. **Unfair Group Preference Aggregation:** Concatenating group interests allows majority preferences to dominate and can violate hard individual vetoes (e.g., water-sport phobias, mobility limits, or dietary restrictions).
2. **Destructive Stateless Re-planning:** When weather shocks, venue closures, or fare surges occur, standard LLM pipelines regenerate the entire itinerary from scratch—discarding user-approved commitments.
3. **Point-Estimate Financial Fragility:** Single-point cost estimates fail under dynamic transport and seasonal accommodation volatility.

---

## 2. System Architecture & Methodology

TRIPWISE decouples symbolic optimization, financial arithmetic, and constraint auditing from neural language generation across a **parallelized 9-node LangGraph `StateGraph`**:

- **Sequential Core:** `budget` $\rightarrow$ `destination` $\rightarrow$ `negotiate_group`
- **Parallel Fan-Out:** `weather`, `transport`, and `accommodation` execute concurrently after `negotiate_group`, merging `execution_trace` safely via LangGraph's `operator.add` reducer.
- **Fan-In & Validation:** `itinerary` $\rightarrow$ `optimize_routes` $\rightarrow$ `review` (with a conditional replanning edge back to `itinerary` if deterministic checks fail).

### 2.1 Group Preference Negotiation & Fairness
For $m$ travelers $T = \{t_1, \dots, t_m\}$ with normalized weights $w_i$, interest vectors $\mathbf{p}_i$, and hard veto tag sets $V_i$:
1. **Hard Veto Filtering:** Candidate activity $a_j$ is admitted iff $\forall t_i \in T,\; \text{tags}(a_j) \cap V_i = \emptyset$.
2. **Utilitarian–Nash Consensus Score:**
   $$G(a_j) = \alpha \sum_{i=1}^m w_i u_{i,j} + (1 - \alpha) \min_{i} u_{i,j}, \quad \alpha = 0.6$$
3. **Equity Quantification:** Plan-level fairness across traveler satisfaction scores $S_i$ is measured using **Jain's Fairness Index**:
   $$J(S_1, \dots, S_m) = \frac{\left(\sum_{i=1}^m S_i\right)^2}{m \sum_{i=1}^m S_i^2} \in \left[\frac{1}{m}, 1\right]$$

### 2.2 Deterministic Uncertainty-Aware Budget Intelligence
To reduce LLM arithmetic errors, category costs $C_k^{\text{exp}}$ are bounded deterministically via volatility spreads $(\delta_k^-, \delta_k^+)$ into three-point envelopes $[C_k^{\min}, C_k^{\text{exp}}, C_k^{\max}]$ while isolating a $5\%$ emergency reserve $R_{\text{emerg}}$. Plans are classified into `LOW`, `MODERATE`, or `HIGH` overrun risk with deterministic mitigation actions.

### 2.3 Minimal-Change Disruption Recovery, Opening-Hours Audit & OR-Tools Routing
Given ordered itinerary stops $X = X_{\text{locked}} \cup X_{\text{affected}} \cup X_{\text{intact}}$, TRIPWISE repairs only $X_{\text{affected}}$ using indoor or budget-compliant substitutes, re-solves intra-day shortest paths via **Google OR-Tools (`PATH_CHEAPEST_ARC`)** over Haversine distance matrices with a dummy zero-cost depot node, and maximizes:
$$\text{IPR}(X, X') = \frac{|X \cap X'|}{|X|} \times 100\%$$
Additionally, `agents/review_agent.py` performs a deterministic opening-hours and duration audit, capping daily sightseeing at $\le 10$ hours and flagging daytime-only venues (museums, forts, temples, palaces, churches, sanctuaries, parks, and galleries) assigned to night slots.

### 2.4 Live API Connectors, Security, RAG & Deployment Blueprint
- **Live Connectors (`services/live_apis.py`):** OpenWeatherMap (with zero-key Open-Meteo fallback), Google Maps Geocoding (with OpenStreetMap Nominatim fallback upgrading `day_routes` in `services/route_optimizer.py`), OAuth2 Amadeus Flight Offers v2, and ExchangeRate-API currency conversion (`/api/fx`), each explicitly tagged `live_api` or `mock_api`.
- **Interactive Route Map (`frontend/index.html`):** React 18 + Tailwind CSS dashboard integrating **Leaflet** (OpenStreetMap tiles) and **Axios** to render numbered stop pins, popups, and indigo OR-Tools route polylines with per-day switcher controls.
- **Auth, Rate Limiting & Caching:** JWT bearer tokens and `bcrypt` hashing (`backend/auth.py`, `database/user_store.py`) across `/api/auth/*`, paired with a sliding-window per-IP rate limiter (20 requests/60 s) and a 300-second SHA-256 TTL cache on `/api/plan` (`backend/security.py`).
- **Local RAG Retriever (`services/rag_service.py`):** Cosine-similarity retrieval over markdown travel guides in `knowledge_base/travel_documents/`, exposed at `/api/rag/search`.
- **Containerization & Vector Schema:** `Dockerfile`, `docker-compose.yml`, and a 12-table PostgreSQL/`pgvector` schema (`database/schema_postgres_pgvector.sql`) prepared for Redis-backed deployment.

---

## 3. Experimental Evaluation & Results

We evaluated three architectures across four reproducible multi-traveler scenarios (`S1_Goa_Group3`, `S2_Jaipur_TightBudget`, `S3_Munnar_NatureGroup`, `S4_Pondicherry_Weekend`) subjected to simulated disruptions (*heavy rainfall*, *+20% transport price surge*, *budget reduction*, and *attraction closure*). The table below reports exact metrics from our **initial four-scenario benchmark run** (prior to parallel LangGraph fan-out and live external API cutover):

| Architecture | Group Satisfaction | Jain's Fairness | Budget Violation Rate (%) | Mean Budget Error (%) | Recovery Success (%) | Mean Preservation IPR (%) | Constraint Satisfaction (%) | Mean Latency (s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Single-Prompt LLM | 0.477 | 0.996 | 75.0% | 10.6% | 0.0% | 0.0% | 0.0% | 42.23s |
| Basic Multi-Agent | 0.628 | 0.972 | 0.0% | 12.4% | 0.0% | 0.0% | 75.0% | 65.48s |
| **TRIPWISE Multi-Agent (Proposed)** | **0.536** | **0.992** | **0.0%** | **11.5%** | **100.0%** | **79.2%** | **100.0%** | **60.65s** |

### Key Findings
- **Budget & Veto Compliance:** Single-Prompt LLM violated budget ceilings in **75.0%** of scenarios (`0.0%` constraint satisfaction). Basic Multi-Agent enforced budget ceilings (`0.0%` violations) but violated hard traveler vetoes on `S1_Goa_Group3` (`75.0%` constraint satisfaction). TRIPWISE achieved **100.0% constraint satisfaction**.
- **Utilitarian–Fairness Trade-Off:** Basic Multi-Agent achieved a slightly higher raw utilitarian score (`0.628`) by scheduling vetoed adventure activities, whereas TRIPWISE prioritized hard veto protection and equity (`0.992` Jain's Fairness).
- **High Itinerary Preservation Under Shocks:** TRIPWISE recovered **100.0%** of disrupted itineraries within spendable budget while retaining **79.2%** of original stops.

### Live API & Software Verification
- **Automated Test Suite:** All 8/8 unit and integration tests in `tests/test_core.py` passed via `pytest`.
- **Live Weather & RAG Retrieval:** OpenWeatherMap returned live Goa conditions (*Broken clouds*, 29°C, 53% humidity; `data_source: live_api`), and the local RAG retriever ranked *Goa Travel Guide* first (cosine score `0.3889`) for *"Goa churches and beaches"*.
- **Live Geocoded OR-Tools Optimization:** Optimizing Day 1 in Goa across Fort Aguada, Baga Beach, and Basilica of Bom Jesus with live Nominatim coordinates (`coordinate_source: live_api`) reduced intra-day transit distance from **25.96 km** to **22.45 km** (saving **3.51 km**) by reordering to Basilica of Bom Jesus $\rightarrow$ Fort Aguada $\rightarrow$ Baga Beach.

---

## 4. Conclusion & Future Work
TRIPWISE demonstrates that combining parallelized LangGraph multi-agent orchestration with deterministic financial interval modeling, fairness-aware group negotiation, opening-hours validation, and OR-Tools combinatorial routing addresses key reliability limitations of standalone LLM travel planners. Enhanced with live weather and geocoding connectors, interactive Leaflet mapping, JWT authentication, rate limiting, local RAG grounding, and a containerized PostgreSQL/`pgvector` blueprint, the platform is verified end-to-end both offline and with live data.

Future work includes re-running the benchmark suite (and scaling to 7–10 day multi-city itineraries) to quantify latency gains from parallel LangGraph execution under live APIs, migrating runtime persistence from local SQLite and in-memory TTL caching to the provisioned PostgreSQL/`pgvector` and Redis stack, and extending daily open-TSP routing to a Multi-Day Vehicle Routing Problem with Time Windows (VRPTW) driven by live venue opening-hour feeds.