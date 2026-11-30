from typing import Dict, List, Tuple
from utils.schemas import (
    AccommodationAgentOutput,
    BudgetAllocation,
    CategoryUncertainty,
    ItineraryAgentOutput,
    TransportAgentOutput,
    TripRequest,
    UncertaintyBudgetReport,
)


# Deterministic (downside_pct, upside_pct) volatility spreads per category
BASE_VOLATILITY: Dict[str, Tuple[float, float]] = {
    "Transportation": (0.08, 0.25),   # Dynamic rail/flight fare surges up to +25%
    "Accommodation": (0.10, 0.18),    # Seasonal occupancy & tax variance up to +18%
    "Food": (0.12, 0.15),             # Dining & cafe variance +/- 12-15%
    "Activities": (0.15, 0.20),       # Entry tickets & local excursion variance up to +20%
}


def _category_spread(category: str, request: TripRequest) -> Tuple[float, float]:
    low_pct, high_pct = BASE_VOLATILITY.get(category, (0.10, 0.15))

    if category == "Transportation":
        mode = (request.transport_preference or "").lower()
        if "flight" in mode:
            high_pct += 0.10
        elif "train" in mode:
            high_pct -= 0.05

    if category == "Accommodation":
        tier = (request.accommodation_preference or "").lower()
        if "luxury" in tier:
            high_pct += 0.07
        elif "budget" in tier:
            high_pct -= 0.04

    return round(max(0.02, low_pct), 4), round(max(0.05, high_pct), 4)


def evaluate_budget_uncertainty(
    request: TripRequest,
    allocation: BudgetAllocation,
    transport_cost: float,
    accommodation_cost: float,
    food_cost: float,
    activities_cost: float,
) -> UncertaintyBudgetReport:
    """
    Deterministically computes three-point cost intervals [min, expected, max],
    emergency reserve coverage, overrun risk level, and concrete cost-mitigation actions.
    """
    expected_map: Dict[str, float] = {
        "Transportation": round(float(transport_cost), 2),
        "Accommodation": round(float(accommodation_cost), 2),
        "Food": round(float(food_cost), 2),
        "Activities": round(float(activities_cost), 2),
    }

    emergency_reserve = round(
        sum(c.allocated_amount for c in allocation.categories if c.category == "Emergency"),
        2,
    )
    total_budget = round(float(allocation.total_budget), 2)
    spendable_budget = round(total_budget - emergency_reserve, 2)

    intervals: List[CategoryUncertainty] = []
    total_min = 0.0
    total_exp = 0.0
    total_max = 0.0

    for cat_name in ["Transportation", "Accommodation", "Food", "Activities"]:
        exp_val = expected_map[cat_name]
        low_pct, high_pct = _category_spread(cat_name, request)
        min_val = round(exp_val * (1.0 - low_pct), 2)
        max_val = round(exp_val * (1.0 + high_pct), 2)

        total_min = round(total_min + min_val, 2)
        total_exp = round(total_exp + exp_val, 2)
        total_max = round(total_max + max_val, 2)

        intervals.append(
            CategoryUncertainty(
                category=cat_name,
                min_cost=min_val,
                expected_cost=exp_val,
                max_cost=max_val,
                volatility_pct=round(high_pct * 100.0, 1),
            )
        )

    expected_buffer = round(spendable_budget - total_exp, 2)
    worst_case_overrun = round(max(0.0, total_max - total_budget), 2)

    if total_max <= spendable_budget:
        risk_level = "LOW"
    elif total_max <= total_budget:
        risk_level = "MODERATE"
    else:
        risk_level = "HIGH"

    mitigations: List[str] = []
    if risk_level in ("MODERATE", "HIGH"):
        target_trim = round(max(0.0, total_max - spendable_budget), 2)
        mitigations.append(
            f"Worst-case cost (₹{total_max:,.2f}) exceeds spendable budget (₹{spendable_budget:,.2f}) "
            f"by ₹{target_trim:,.2f}; trim ₹{target_trim:,.2f} to protect the ₹{emergency_reserve:,.2f} emergency reserve."
        )
        highest_var = max(intervals, key=lambda x: x.max_cost - x.expected_cost)
        spread_amt = round(highest_var.max_cost - highest_var.expected_cost, 2)
        mitigations.append(
            f"Highest cost volatility is in {highest_var.category} (+₹{spread_amt:,.2f} upside risk): "
            f"lock fixed-fare bookings early or shift to lower-tier options."
        )
        if accommodation_cost > 0:
            stay_save = round(accommodation_cost * 0.20, 2)
            mitigations.append(
                f"Switching to a value/homestay tier saves ~₹{stay_save:,.2f} (20% accommodation reduction)."
            )
        if activities_cost > 0:
            act_save = round(activities_cost * 0.25, 2)
            mitigations.append(
                f"Replacing 1 paid excursion with free heritage/beach walks saves ~₹{act_save:,.2f}."
            )
    else:
        mitigations.append(
            f"Budget is resilient even under worst-case surge (+₹{round(spendable_budget - total_max, 2):,.2f} headroom above upper bound)."
        )

    return UncertaintyBudgetReport(
        total_budget=total_budget,
        spendable_budget=spendable_budget,
        emergency_reserve=emergency_reserve,
        total_min_cost=total_min,
        total_expected_cost=total_exp,
        total_max_cost=total_max,
        expected_buffer=expected_buffer,
        worst_case_overrun=worst_case_overrun,
        risk_level=risk_level,
        category_intervals=intervals,
        mitigation_suggestions=mitigations,
        data_source="deterministic_calculation",
    )


def evaluate_from_agent_outputs(
    request: TripRequest,
    allocation: BudgetAllocation,
    transport: TransportAgentOutput,
    accommodation: AccommodationAgentOutput,
    itinerary: ItineraryAgentOutput,
) -> UncertaintyBudgetReport:
    """
    Extracts chosen agent cost estimates and runs deterministic three-point uncertainty analysis.
    """
    t_idx = min(transport.recommended_option_index, len(transport.options) - 1) if transport.options else 0
    a_idx = min(accommodation.recommended_option_index, len(accommodation.options) - 1) if accommodation.options else 0

    transport_cost = transport.options[t_idx].estimated_total_cost if transport.options else 0.0
    accommodation_cost = accommodation.options[a_idx].estimated_total_cost if accommodation.options else 0.0
    daily_sum = round(sum(d.estimated_day_cost for d in itinerary.days), 2)
    food_est = round(daily_sum * 0.65, 2)
    activities_est = round(daily_sum - food_est, 2)

    return evaluate_budget_uncertainty(
        request=request,
        allocation=allocation,
        transport_cost=transport_cost,
        accommodation_cost=accommodation_cost,
        food_cost=food_est,
        activities_cost=activities_est,
    )