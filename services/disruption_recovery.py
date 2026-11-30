from typing import Any, Dict, List, Set
from services.budget_engine import allocate_budget, validate_estimated_expenses
from services.route_optimizer import optimize_itinerary_routes
from utils.schemas import (
    ActivityItem,
    DayItinerary,
    DisruptionScenario,
    RecoveryActionLog,
    RecoveryReport,
    TripRequest,
)


OUTDOOR_KEYWORDS = {
    "beach", "fort", "waterfall", "trek", "cruise", "boat", "sanctuary",
    "island", "water", "park", "garden", "market", "sunset", "kayak", "scuba",
}


def _is_outdoor_activity(act: ActivityItem) -> bool:
    text = f"{act.place_name} {act.description}".lower()
    return any(kw in text for kw in OUTDOOR_KEYWORDS)


def _pick_indoor_replacement(
    original: ActivityItem,
    indoor_backups: List[str],
    used_replacements: Set[str],
    cost_cap_ratio: float = 0.85,
) -> ActivityItem:
    chosen_name = ""
    for candidate in indoor_backups:
        if candidate not in used_replacements:
            chosen_name = candidate
            used_replacements.add(candidate)
            break
    if not chosen_name:
        chosen_name = f"Local Heritage Museum & Covered Cultural Gallery ({original.area})"

    new_cost = round(original.estimated_cost_total * cost_cap_ratio, 2)
    return ActivityItem(
        time_slot=original.time_slot,
        place_name=chosen_name,
        area=original.area,
        description=f"Weather/disruption-resilient indoor alternative replacing '{original.place_name}' in {original.area}.",
        estimated_duration_hours=original.estimated_duration_hours,
        estimated_cost_total=new_cost,
    )


def recover_from_disruption(
    plan_result: Dict[str, Any],
    scenario: DisruptionScenario,
) -> Dict[str, Any]:
    """
    Executes minimal-change itinerary recovery under a simulated or detected disruption:
      - Preserves all locked/completed activities and unaffected stops.
      - Repairs only invalidated slots or budget-violating items.
      - Re-optimizes modified days via Google OR-Tools and recalculates deterministic budget fit.
    """
    request: TripRequest = plan_result["request"]
    destination: str = plan_result["resolved_destination"]
    allocation = plan_result["budget_allocation"]
    transport = plan_result["transport_output"]
    accommodation = plan_result["accommodation_output"]
    itinerary = plan_result["itinerary_output"]
    weather = plan_result["weather_output"]

    locked_set = {name.strip().lower() for name in scenario.locked_activity_names if name.strip()}
    indoor_backups = list(weather.indoor_backup_ideas) if weather else []

    t_idx = min(transport.recommended_option_index, len(transport.options) - 1) if transport.options else 0
    a_idx = min(accommodation.recommended_option_index, len(accommodation.options) - 1) if accommodation.options else 0

    transport_cost = float(transport.options[t_idx].estimated_total_cost) if transport.options else 0.0
    accommodation_cost = float(accommodation.options[a_idx].estimated_total_cost) if accommodation.options else 0.0
    original_daily_sum = round(sum(d.estimated_day_cost for d in itinerary.days), 2)
    original_total_cost = round(transport_cost + accommodation_cost + original_daily_sum, 2)

    # Apply scenario-level financial or group parameter shifts deterministically
    effective_request = request.model_copy()
    if scenario.scenario_type == "transport_price_surge":
        surge = max(0.0, float(scenario.severity_value))
        transport_cost = round(transport_cost * (1.0 + surge), 2)
    elif scenario.scenario_type == "reduced_budget":
        new_budget = float(scenario.severity_value) if scenario.severity_value > 100 else round(request.total_budget * (1.0 - scenario.severity_value), 2)
        effective_request = effective_request.model_copy(update={"total_budget": max(1000.0, new_budget)})
        allocation = allocate_budget(effective_request)
    elif scenario.scenario_type == "group_size_change":
        new_pax = max(1, int(round(scenario.severity_value)))
        scale = new_pax / max(1, request.travellers)
        effective_request = effective_request.model_copy(update={"travellers": new_pax})
        allocation = allocate_budget(effective_request)
        transport_cost = round(transport_cost * scale, 2)
        accommodation_cost = round(accommodation_cost * math_ceil_rooms(new_pax, request.travellers), 2)

    spendable_budget = round(
        sum(c.allocated_amount for c in allocation.categories if c.category != "Emergency"),
        2,
    )

    all_original_names: List[str] = [
        act.place_name for day in itinerary.days for act in day.activities
    ]
    affected_items: List[str] = []
    preserved_items: List[str] = []
    actions_taken: List[RecoveryActionLog] = []
    used_replacements: Set[str] = set()
    updated_days: List[DayItinerary] = []

    target_lower = scenario.target_name.strip().lower()

    for day in itinerary.days:
        new_activities: List[ActivityItem] = []
        day_cost_delta = 0.0

        for act in day.activities:
            act_lower = act.place_name.strip().lower()
            is_locked = act_lower in locked_set

            # Determine if this specific activity is invalidated
            invalidated = False
            reason = ""
            if not is_locked:
                if scenario.scenario_type == "heavy_rainfall" and _is_outdoor_activity(act):
                    invalidated = True
                    reason = "Heavy rainfall disruption: outdoor stop swapped to covered indoor alternative."
                elif scenario.scenario_type == "attraction_closure":
                    if (target_lower and target_lower in act_lower) or (not target_lower and day.day == 1 and act.time_slot == "Afternoon"):
                        invalidated = True
                        reason = f"Attraction closure detected for '{act.place_name}'."

            if invalidated:
                affected_items.append(act.place_name)
                replacement = _pick_indoor_replacement(act, indoor_backups, used_replacements)
                delta = round(replacement.estimated_cost_total - act.estimated_cost_total, 2)
                day_cost_delta = round(day_cost_delta + delta, 2)
                new_activities.append(replacement)
                actions_taken.append(
                    RecoveryActionLog(
                        day=day.day,
                        original_activity=act.place_name,
                        replacement_activity=replacement.place_name,
                        reason=reason,
                        cost_delta=delta,
                    )
                )
            else:
                preserved_items.append(act.place_name)
                new_activities.append(act.model_copy())

        new_day_cost = round(max(0.0, day.estimated_day_cost + day_cost_delta), 2)
        updated_days.append(
            day.model_copy(update={"activities": new_activities, "estimated_day_cost": new_day_cost})
        )

    # Budget-overrun minimal-change trim for cost/budget/group shocks
    current_daily_sum = round(sum(d.estimated_day_cost for d in updated_days), 2)
    projected_total = round(transport_cost + accommodation_cost + current_daily_sum, 2)

    if projected_total > spendable_budget:
        overrun = round(projected_total - spendable_budget, 2)
        # Trim highest-cost non-locked activities first until overrun is resolved
        candidates_to_trim = []
        for d_idx, day in enumerate(updated_days):
            for a_idx_act, act in enumerate(day.activities):
                if act.place_name.strip().lower() not in locked_set and act.estimated_cost_total > 200:
                    candidates_to_trim.append((act.estimated_cost_total, d_idx, a_idx_act))
        candidates_to_trim.sort(reverse=True)

        for _, d_idx, a_idx_act in candidates_to_trim:
            if overrun <= 0:
                break
            day = updated_days[d_idx]
            act = day.activities[a_idx_act]
            free_alt = ActivityItem(
                time_slot=act.time_slot,
                place_name=f"Self-Guided Heritage & Scenic Walk ({act.area})",
                area=act.area,
                description=f"Zero-fee local walk replacing paid activity '{act.place_name}' to absorb ₹{overrun:,.0f} budget shock.",
                estimated_duration_hours=act.estimated_duration_hours,
                estimated_cost_total=0.0,
            )
            saved = act.estimated_cost_total
            overrun = round(overrun - saved, 2)
            if act.place_name in preserved_items:
                preserved_items.remove(act.place_name)
            if act.place_name not in affected_items:
                affected_items.append(act.place_name)

            acts_copy = list(day.activities)
            acts_copy[a_idx_act] = free_alt
            updated_days[d_idx] = day.model_copy(
                update={
                    "activities": acts_copy,
                    "estimated_day_cost": round(max(0.0, day.estimated_day_cost - saved), 2),
                }
            )
            actions_taken.append(
                RecoveryActionLog(
                    day=day.day,
                    original_activity=act.place_name,
                    replacement_activity=free_alt.place_name,
                    reason=f"Budget shock mitigation ({scenario.scenario_type}): eliminated paid entry fee.",
                    cost_delta=-saved,
                )
            )

    # Re-optimize intra-day paths using Google OR-Tools after swaps
    reoptimized_days, new_route_metrics = optimize_itinerary_routes(destination, updated_days)

    final_daily_sum = round(sum(d.estimated_day_cost for d in reoptimized_days), 2)
    recovered_total_cost = round(transport_cost + accommodation_cost + final_daily_sum, 2)

    total_slots = max(1, len(all_original_names))
    ipr = round((len(preserved_items) / total_slots) * 100.0, 2)

    food_est = round(final_daily_sum * 0.65, 2)
    activities_est = round(final_daily_sum - food_est, 2)
    new_expense_summary = validate_estimated_expenses(
        allocation=allocation,
        transport_cost=transport_cost,
        accommodation_cost=accommodation_cost,
        food_cost=food_est,
        activities_cost=activities_est,
    )

    summary = (
        f"Scenario '{scenario.scenario_type}': Preserved {len(preserved_items)}/{total_slots} "
        f"activities (IPR: {ipr:.1f}%). Cost adjusted from ₹{original_total_cost:,.0f} to "
        f"₹{recovered_total_cost:,.0f} (Within spendable budget: {new_expense_summary['within_budget']})."
    )

    report = RecoveryReport(
        scenario_type=scenario.scenario_type,
        affected_items=affected_items,
        preserved_items=preserved_items,
        itinerary_preservation_rate=ipr,
        original_total_cost=original_total_cost,
        recovered_total_cost=recovered_total_cost,
        within_budget_after_recovery=bool(new_expense_summary["within_budget"]),
        actions_taken=actions_taken,
        recovery_summary=summary,
    )

    updated_plan = dict(plan_result)
    updated_plan["request"] = effective_request
    updated_plan["budget_allocation"] = allocation
    updated_plan["itinerary_output"] = itinerary.model_copy(update={"days": reoptimized_days})
    updated_plan["route_metrics"] = new_route_metrics
    updated_plan["expense_summary"] = new_expense_summary
    updated_plan["recovery_report"] = report
    updated_plan["execution_trace"] = list(plan_result.get("execution_trace", [])) + [
        f"TRIPWISE Disruption Recovery: {summary}"
    ]
    return updated_plan


def math_ceil_rooms(new_pax: int, old_pax: int) -> float:
    old_rooms = max(1, (old_pax + 1) // 2)
    new_rooms = max(1, (new_pax + 1) // 2)
    return new_rooms / old_rooms