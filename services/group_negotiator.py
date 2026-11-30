import math
from typing import Dict, List
from utils.llm import generate_structured
from utils.schemas import (
    CandidateActivity,
    CandidatePoolOutput,
    GroupNegotiationReport,
    NegotiatedActivityScore,
    TravelerProfile,
)


INTEREST_TAXONOMY = [
    "Beaches",
    "Adventure",
    "Nature",
    "Historical Places",
    "Food",
    "Shopping",
    "Sightseeing",
    "Spiritual & Culture",
]


def _normalize_weights(profiles: List[TravelerProfile]) -> Dict[str, float]:
    total_w = sum(p.weight for p in profiles)
    if total_w <= 0:
        return {p.name: 1.0 / len(profiles) for p in profiles}
    return {p.name: p.weight / total_w for p in profiles}


def _preference_vector(interests: List[str]) -> List[float]:
    lowered = {i.strip().lower() for i in interests}
    return [1.0 if cat.lower() in lowered else 0.0 for cat in INTEREST_TAXONOMY]


def _activity_vector(category: str, tags: List[str]) -> List[float]:
    combined = " ".join([category] + tags).lower()
    vec = []
    for cat in INTEREST_TAXONOMY:
        keyword = cat.lower().split()[0]
        vec.append(1.0 if keyword in combined else 0.15)
    return vec


def _cosine_similarity(v1: List[float], v2: List[float]) -> float:
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.5
    return round(min(1.0, max(0.0, dot / (norm1 * norm2))), 4)


def compute_jains_fairness(satisfaction_scores: Dict[str, float]) -> float:
    """
    Computes Jain's Fairness Index J(S) = (sum(S_i))^2 / (m * sum(S_i^2)) in [1/m, 1.0].
    """
    values = list(satisfaction_scores.values())
    m = len(values)
    if m == 0:
        return 1.0
    denom = m * sum(v * v for v in values)
    if denom == 0.0:
        return 1.0
    numerator = sum(values) ** 2
    return round(numerator / denom, 4)


DEFAULT_CANDIDATE_POOL: List[CandidateActivity] = [
    CandidateActivity(name="Fort Aguada Heritage Walk", category="Historical Places", tags=["heritage", "sightseeing", "outdoor"], estimated_cost_per_person=300.0),
    CandidateActivity(name="Basilica of Bom Jesus & Old Goa Tour", category="Historical Places", tags=["heritage", "indoor", "spiritual"], estimated_cost_per_person=250.0),
    CandidateActivity(name="Fontainhas Latin Quarter Food & Heritage Trail", category="Food", tags=["food", "heritage", "vegetarian_friendly"], estimated_cost_per_person=900.0),
    CandidateActivity(name="Scuba Diving & Jet Ski at Grande Island", category="Adventure", tags=["water_sports", "adventure", "outdoor"], estimated_cost_per_person=2800.0),
    CandidateActivity(name="Dudhsagar Forest & Spice Plantation Excursion", category="Nature", tags=["nature", "sightseeing", "outdoor"], estimated_cost_per_person=1600.0),
    CandidateActivity(name="Palolem Sunset Beach & Coastal Cafe Evening", category="Beaches", tags=["beaches", "relaxing", "food"], estimated_cost_per_person=750.0),
    CandidateActivity(name="Salim Ali Bird Sanctuary Mangrove Boat Ride", category="Nature", tags=["nature", "relaxing", "outdoor"], estimated_cost_per_person=500.0),
    CandidateActivity(name="Goan Culinary Cooking Workshop", category="Food", tags=["food", "indoor", "vegetarian_friendly"], estimated_cost_per_person=1200.0),
]


def generate_candidate_activities(
    destination: str,
    profiles: List[TravelerProfile],
    count: int = 12,
) -> List[CandidateActivity]:
    """
    Uses Gemini structured output to propose diverse destination-specific candidate
    activities; falls back deterministically to DEFAULT_CANDIDATE_POOL if API is unavailable.
    """
    all_interests = sorted({i for p in profiles for i in p.interests})
    prompt = (
        f"Destination: {destination}\n"
        f"Combined Group Interests: {', '.join(all_interests)}\n"
        f"Generate {count} distinct, realistic candidate activities/attractions in {destination}. "
        f"For each activity, assign a primary category from {INTEREST_TAXONOMY}, "
        "3-5 descriptive lowercase tags (e.g., 'outdoor', 'water_sports', 'trekking', 'indoor', "
        "'heritage', 'vegetarian_friendly', 'nightlife', 'relaxing'), and estimated_cost_per_person in INR."
    )
    try:
        pool = generate_structured(
            prompt=prompt,
            response_schema=CandidatePoolOutput,
            system_instruction="You are a destination activity cataloger. Output realistic, varied candidate experiences.",
        )
        return pool.candidates if pool.candidates else DEFAULT_CANDIDATE_POOL
    except Exception:
        return DEFAULT_CANDIDATE_POOL

def negotiate_group_preferences(
    destination: str,
    profiles: List[TravelerProfile],
    candidates: List[CandidateActivity] | None = None,
    alpha: float = 0.6,
    top_k: int = 8,
) -> GroupNegotiationReport:
    """
    Executes deterministic multi-traveler preference negotiation:
      1. Detects conflicting interests & active vetoes across profiles.
      2. Filters out activities matching any traveler's hard veto tags.
      3. Computes individual suitability u_{i,j} and Utilitarian-Nash consensus score G(a_j).
      4. Computes per-traveler satisfaction S_i and Jain's Fairness Index J.
    """
    if not profiles:
        return GroupNegotiationReport(
            traveler_count=1,
            jains_fairness_index=1.0,
            negotiation_summary="Single-traveler mode: no multi-party conflict resolution required.",
        )

    if candidates is None:
        candidates = generate_candidate_activities(destination, profiles)

    weights = _normalize_weights(profiles)
    pref_vectors = {p.name: _preference_vector(p.interests) for p in profiles}

    # 1. Identify interest conflicts & active vetoes
    interest_counts: Dict[str, int] = {}
    for p in profiles:
        for item in p.interests:
            interest_counts[item] = interest_counts.get(item, 0) + 1

    conflicting_interests = [
        f"{interest} (wanted by {cnt}/{len(profiles)} travelers)"
        for interest, cnt in sorted(interest_counts.items())
        if cnt < len(profiles)
    ]

    active_vetoes = sorted({v.strip().lower() for p in profiles for v in p.vetoed_tags if v.strip()})

    # 2. Evaluate every candidate activity deterministically
    admissible: List[NegotiatedActivityScore] = []
    vetoed_list: List[NegotiatedActivityScore] = []

    for act in candidates:
        act_tags = {t.strip().lower() for t in act.tags} | {act.category.strip().lower()}
        vetoed_by = [
            p.name
            for p in profiles
            if any(v.strip().lower() in act_tags for v in p.vetoed_tags if v.strip())
        ]

        act_vec = _activity_vector(act.category, act.tags)
        indiv_scores = {
            p.name: _cosine_similarity(pref_vectors[p.name], act_vec)
            for p in profiles
        }

        if vetoed_by:
            vetoed_list.append(
                NegotiatedActivityScore(
                    activity_name=act.name,
                    category=act.category,
                    is_vetoed=True,
                    vetoed_by=vetoed_by,
                    individual_scores=indiv_scores,
                    consensus_score=0.0,
                    explanation=f"Excluded due to hard veto by: {', '.join(vetoed_by)}.",
                )
            )
            continue

        utilitarian = sum(weights[name] * score for name, score in indiv_scores.items())
        egalitarian_min = min(indiv_scores.values()) if indiv_scores else 0.0
        consensus = round(alpha * utilitarian + (1.0 - alpha) * egalitarian_min, 4)

        best_match = max(indiv_scores.items(), key=lambda x: x[1])[0]
        explanation = (
            f"Consensus {consensus:.2f} (avg {utilitarian:.2f}, min {egalitarian_min:.2f}); "
            f"strongest fit for {best_match} with zero vetoes."
        )

        admissible.append(
            NegotiatedActivityScore(
                activity_name=act.name,
                category=act.category,
                is_vetoed=False,
                vetoed_by=[],
                individual_scores=indiv_scores,
                consensus_score=consensus,
                explanation=explanation,
            )
        )

    # Sort admissible activities by descending consensus score
    admissible.sort(key=lambda x: x.consensus_score, reverse=True)
    selected = admissible[:top_k]

    # 3. Compute plan-level individual satisfaction S_i and Jain's Fairness Index J
    indiv_satisfaction: Dict[str, float] = {}
    for p in profiles:
        if selected:
            mean_s = sum(item.individual_scores.get(p.name, 0.0) for item in selected) / len(selected)
        else:
            mean_s = 0.0
        indiv_satisfaction[p.name] = round(mean_s, 4)

    fairness = compute_jains_fairness(indiv_satisfaction)

    summary = (
        f"Negotiated {len(selected)} veto-free activities across {len(profiles)} travelers "
        f"(excluded {len(vetoed_list)} vetoed items). Jain's Fairness Index: {fairness:.4f}."
    )

    return GroupNegotiationReport(
        traveler_count=len(profiles),
        conflicting_interests=conflicting_interests,
        active_vetoes=active_vetoes,
        ranked_activities=selected,
        vetoed_activities=vetoed_list,
        individual_satisfaction=indiv_satisfaction,
        jains_fairness_index=fairness,
        negotiation_summary=summary,
        data_source="deterministic_calculation",
    )