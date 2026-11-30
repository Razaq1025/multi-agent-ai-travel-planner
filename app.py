import pandas as pd
import streamlit as st
from pydantic import ValidationError

from agents.itinerary_agent import refine_itinerary
from agents.review_agent import run_review_agent
from services.disruption_recovery import recover_from_disruption
from services.langgraph_planner import run_multi_agent_planner
from services.route_optimizer import optimize_itinerary_routes
from services.uncertainty_budget import evaluate_from_agent_outputs
from utils.schemas import DisruptionScenario, TravelerProfile, TripRequest


st.set_page_config(
    page_title="TRIPWISE — Multi-Agent AI Travel Planner",
    page_icon="🧭",
    layout="wide",
)

st.title("🧭 TRIPWISE — Multi-Agent AI Travel Resilience & Negotiation Engine")
st.caption(
    "LangGraph Multi-Agent Orchestration • Group Preference Negotiation (Jain's Fairness) • "
    "Deterministic Uncertainty Budgeting • Minimal-Change Disruption Recovery & Google OR-Tools"
)

st.divider()

with st.form("travel_planner_form"):
    st.subheader("1. Trip Basics & Budget")
    col1, col2, col3 = st.columns(3)

    with col1:
        starting_location = st.text_input(
            "Starting Location *",
            placeholder="e.g. Visakhapatnam",
        )
        destination = st.text_input(
            "Preferred Destination (Optional)",
            placeholder="Leave blank to let Destination Agent recommend",
        )

    with col2:
        days = st.number_input("Number of Days *", min_value=1, max_value=30, value=3)
        travellers = st.number_input("Number of Travellers *", min_value=1, max_value=20, value=2)

    with col3:
        total_budget = st.number_input(
            "Total Budget (₹ INR) *",
            min_value=1000,
            value=25000,
            step=1000,
        )
        travel_month = st.selectbox(
            "Travel Month",
            [
                "Flexible",
                "January",
                "February",
                "March",
                "April",
                "May",
                "June",
                "July",
                "August",
                "September",
                "October",
                "November",
                "December",
            ],
            index=11,
        )

    st.subheader("2. Preferences & Constraints")
    pcol1, pcol2, pcol3 = st.columns(3)

    with pcol1:
        interests = st.multiselect(
            "Primary Group Interests *",
            [
                "Beaches",
                "Adventure",
                "Nature",
                "Historical Places",
                "Food",
                "Shopping",
                "Sightseeing",
                "Spiritual & Culture",
            ],
            default=["Beaches", "Historical Places", "Food"],
        )

    with pcol2:
        transport_preference = st.selectbox(
            "Preferred Transportation",
            ["Any", "Train", "Flight", "Bus", "Road / Car"],
        )
        accommodation_preference = st.selectbox(
            "Accommodation Tier",
            ["Budget", "Mid-range", "Luxury"],
            index=1,
        )

    with pcol3:
        dietary_preferences = st.selectbox(
            "Dietary Preferences",
            ["No restrictions", "Vegetarian", "Vegan", "Halal", "Jain", "Seafood Lover"],
        )
        additional_notes = st.text_input(
            "Additional Requirements",
            placeholder="e.g. Avoid hectic mornings, kid-friendly, beachside stay",
        )

    with st.expander("🤝 TRIPWISE Feature 1: Multi-Traveler Group Profiles & Hard Vetoes (Optional)", expanded=False):
        st.caption(
            "Configure individual traveler profiles when planning for a group with conflicting preferences or hard activity vetoes."
        )
        enable_group = st.checkbox("Enable Multi-Traveler Group Preference Negotiation", value=True)
        gcol1, gcol2 = st.columns(2)
        with gcol1:
            t1_name = st.text_input("Traveler 1 Name", value="Traveler 1")
            t1_interests = st.multiselect(
                "Traveler 1 Interests",
                ["Beaches", "Adventure", "Nature", "Historical Places", "Food", "Shopping", "Sightseeing", "Spiritual & Culture"],
                default=["Adventure", "Beaches"],
                key="t1_int",
            )
            t1_vetoes = st.text_input("Traveler 1 Vetoed Tags (comma-separated)", placeholder="e.g. trekking")
        with gcol2:
            t2_name = st.text_input("Traveler 2 Name", value="Traveler 2")
            t2_interests = st.multiselect(
                "Traveler 2 Interests",
                ["Beaches", "Adventure", "Nature", "Historical Places", "Food", "Shopping", "Sightseeing", "Spiritual & Culture"],
                default=["Historical Places", "Food"],
                key="t2_int",
            )
            t2_vetoes = st.text_input("Traveler 2 Vetoed Tags (comma-separated)", value="water_sports")

    submitted = st.form_submit_button("🚀 Generate TRIPWISE Multi-Agent Plan", width="stretch")


if submitted:
    if not starting_location.strip():
        st.error("Please enter your starting location.")
    elif not interests:
        st.error("Please select at least one travel interest.")
    else:
        profiles = []
        if enable_group and int(travellers) >= 2:
            profiles = [
                TravelerProfile(
                    name=t1_name.strip() or "Traveler 1",
                    interests=t1_interests or interests,
                    vetoed_tags=[v.strip() for v in t1_vetoes.split(",") if v.strip()],
                ),
                TravelerProfile(
                    name=t2_name.strip() or "Traveler 2",
                    interests=t2_interests or interests,
                    vetoed_tags=[v.strip() for v in t2_vetoes.split(",") if v.strip()],
                ),
            ]

        try:
            trip_request = TripRequest(
                starting_location=starting_location.strip(),
                destination=destination.strip() if destination.strip() else None,
                days=int(days),
                travellers=int(travellers),
                total_budget=float(total_budget),
                interests=interests,
                transport_preference=transport_preference,
                accommodation_preference=accommodation_preference,
                travel_month=None if travel_month == "Flexible" else travel_month,
                dietary_preferences=dietary_preferences,
                additional_notes=additional_notes.strip(),
                traveler_profiles=profiles,
            )
        except ValidationError as ve:
            st.error(f"Input validation error: {ve}")
            st.stop()

        with st.spinner("Running TRIPWISE LangGraph pipeline, fairness negotiation & OR-Tools optimization..."):
            st.session_state["travel_plan"] = run_multi_agent_planner(trip_request)


if "travel_plan" in st.session_state:
    result = st.session_state["travel_plan"]
    trip_request = result["request"]
    neg_out = result.get("negotiation_output")
    unc_out = result.get("uncertainty_report")

    st.success(f"TRIPWISE travel plan ready for **{result['resolved_destination']}**!")

    with st.expander("🧠 Multi-Agent LangGraph Execution Trace & OR-Tools Report", expanded=False):
        for step in result["execution_trace"]:
            st.write(f"✅ {step}")
        review = result["review_report"]
        metrics = result.get("route_metrics") or {}
        st.info(f"**Budget Validation:** {review.budget_status}")
        st.info(f"**Schedule Validation:** {review.schedule_status}")
        if metrics:
            st.info(
                f"**OR-Tools Spatial Optimization:** Solver `{metrics.get('solver')}` • "
                f"Transit Distance: `{metrics.get('optimized_transit_km')} km` "
                f"(Saved `{metrics.get('distance_saved_km')} km`; Coordinate source: `{metrics.get('coordinate_source')}`)"
            )

    expense = result["expense_summary"]
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Destination", result["resolved_destination"])
    m2.metric("Duration / Group", f"{trip_request.days}D / {trip_request.travellers} Pax")
    m3.metric(
        "Estimated Cost",
        f"₹{expense['total_estimated_cost']:,.0f}",
        delta=f"₹{expense['remaining_or_overrun']:,.0f} buffer"
        if expense["within_budget"]
        else f"-₹{abs(expense['remaining_or_overrun']):,.0f} overrun",
    )
    m4.metric(
        "Group Fairness (Jain's)",
        f"{neg_out.jains_fairness_index:.3f}" if neg_out else "1.000",
    )
    m5.metric(
        "Cost Uncertainty Risk",
        unc_out.risk_level if unc_out else "LOW",
        delta=f"Max ₹{unc_out.total_max_cost:,.0f}" if unc_out else None,
    )

    st.divider()

    tab_itin, tab_group, tab_budget, tab_recovery, tab_stay_travel = st.tabs(
        [
            "🗓️ Day-wise Itinerary",
            "🤝 Group Fairness & Vetoes",
            "📊 Uncertainty Budget Intelligence",
            "🛡️ Disruption Recovery Simulator",
            "🚆 Transport, Stay & Weather",
        ]
    )

    # TAB 1: Day-wise Itinerary & Interactive Modification
    with tab_itin:
        itin_out = result["itinerary_output"]
        st.caption(f"Data Source: `{itin_out.data_source}` (Fairness-aligned & OR-Tools route-ordered)")

        for day in itin_out.days:
            with st.expander(
                f"Day {day.day}: {day.theme} — Zone: {day.area_focus} (Est. ₹{day.estimated_day_cost:,.0f})",
                expanded=True,
            ):
                for act in day.activities:
                    st.markdown(
                        f"**{act.time_slot} — {act.place_name}** ({act.area}) • "
                        f"⏱️ {act.estimated_duration_hours} hrs • 💵 Est. ₹{act.estimated_cost_total:,.0f}"
                    )
                    st.write(act.description)
                if day.recommended_restaurants:
                    st.markdown(
                        "🍽️ **Recommended Restaurants & Local Food:** "
                        + ", ".join(day.recommended_restaurants)
                    )

        st.divider()
        st.subheader("✏️ Modify Your Existing Itinerary")
        with st.form("modify_itinerary_form"):
            mod_text = st.text_input(
                "What would you like to change?",
                placeholder="e.g. Make Day 2 more relaxed and replace afternoon shopping with a local museum",
            )
            mod_submitted = st.form_submit_button("🔄 Update Itinerary & Re-Optimize Routes")

        if mod_submitted and mod_text.strip():
            with st.spinner("Refining itinerary, re-running OR-Tools & recalculating uncertainty bounds..."):
                updated_itin = refine_itinerary(
                    request=trip_request,
                    resolved_destination=result["resolved_destination"],
                    allocation=result["budget_allocation"],
                    current_itinerary=itin_out,
                    modification_instruction=mod_text.strip(),
                )
                opt_days, new_metrics = optimize_itinerary_routes(
                    destination=result["resolved_destination"],
                    days=updated_itin.days,
                )
                updated_itin = updated_itin.model_copy(update={"days": opt_days})
                new_review = run_review_agent(
                    request=trip_request,
                    allocation=result["budget_allocation"],
                    transport=result["transport_output"],
                    accommodation=result["accommodation_output"],
                    itinerary=updated_itin,
                )
                result["itinerary_output"] = updated_itin
                result["route_metrics"] = new_metrics
                result["review_report"] = new_review
                result["uncertainty_report"] = evaluate_from_agent_outputs(
                    request=trip_request,
                    allocation=result["budget_allocation"],
                    transport=result["transport_output"],
                    accommodation=result["accommodation_output"],
                    itinerary=updated_itin,
                )
                st.session_state["travel_plan"] = result
            st.rerun()

    # TAB 2: Group Preference Negotiation & Fairness
    with tab_group:
        st.subheader("🤝 TRIPWISE Feature 1: Multi-Traveler Group Negotiation")
        if neg_out and neg_out.traveler_count > 1:
            st.info(neg_out.negotiation_summary)
            g1, g2 = st.columns(2)
            with g1:
                st.markdown("**Individual Satisfaction Scores ($S_i$):**")
                for name, score in neg_out.individual_satisfaction.items():
                    st.write(f"- **{name}:** `{score:.3f}`")
                if neg_out.conflicting_interests:
                    st.markdown("**Detected Interest Conflicts:**")
                    for c in neg_out.conflicting_interests:
                        st.write(f"- {c}")
            with g2:
                st.markdown(f"**Jain's Fairness Index:** `{neg_out.jains_fairness_index:.4f}`")
                st.markdown(
                    "**Active Hard Vetoes:** "
                    + (", ".join(neg_out.active_vetoes) if neg_out.active_vetoes else "None")
                )
                if neg_out.vetoed_activities:
                    st.markdown("**Excluded Vetoed Activities:**")
                    for v in neg_out.vetoed_activities:
                        st.write(f"- ~~{v.activity_name}~~ ({v.explanation})")

            if neg_out.ranked_activities:
                st.markdown("#### Consensus-Ranked Activity Pool")
                neg_rows = [
                    {
                        "Activity": a.activity_name,
                        "Category": a.category,
                        "Consensus Score": f"{a.consensus_score:.3f}",
                        "Selection Rationale": a.explanation,
                    }
                    for a in neg_out.ranked_activities
                ]
                st.dataframe(pd.DataFrame(neg_rows), width="stretch", hide_index=True)
        else:
            st.write("Single preference profile active. Enable Multi-Traveler Profiles in the form above to view conflict resolution and Jain's Fairness metrics.")

    # TAB 3: Uncertainty-Aware Budget Intelligence
    with tab_budget:
        st.subheader("📊 TRIPWISE Feature 3: Deterministic Uncertainty-Aware Budget Intelligence")
        alloc = result["budget_allocation"]
        st.caption(f"Data Source: `{alloc.data_source}` (Zero LLM arithmetic)")

        budget_rows = [
            {
                "Category": c.category,
                "Share (%)": f"{c.percentage:.1f}%",
                "Allocated Total (₹)": f"₹{c.allocated_amount:,.2f}",
                "Per Person (₹)": f"₹{c.per_person_amount:,.2f}",
                "Notes": c.notes,
            }
            for c in alloc.categories
        ]
        st.dataframe(pd.DataFrame(budget_rows), width="stretch", hide_index=True)

        if unc_out:
            st.markdown(f"#### Three-Point Cost Uncertainty Envelope (Risk Level: **{unc_out.risk_level}**)")
            u1, u2, u3, u4 = st.columns(4)
            u1.metric("Optimistic Min Cost", f"₹{unc_out.total_min_cost:,.0f}")
            u2.metric("Expected Cost", f"₹{unc_out.total_expected_cost:,.0f}")
            u3.metric("Worst-Case Max Cost", f"₹{unc_out.total_max_cost:,.0f}")
            u4.metric("Emergency Reserve", f"₹{unc_out.emergency_reserve:,.0f}")

            int_rows = [
                {
                    "Category": ci.category,
                    "Min Cost (₹)": f"₹{ci.min_cost:,.2f}",
                    "Expected Cost (₹)": f"₹{ci.expected_cost:,.2f}",
                    "Max Cost (₹)": f"₹{ci.max_cost:,.2f}",
                    "Upside Volatility": f"+{ci.volatility_pct:.1f}%",
                }
                for ci in unc_out.category_intervals
            ]
            st.dataframe(pd.DataFrame(int_rows), width="stretch", hide_index=True)

            st.markdown("**Deterministic Risk Mitigation Recommendations:**")
            for m in unc_out.mitigation_suggestions:
                st.write(f"- {m}")

    # TAB 4: Predictive Disruption Detection & Minimal-Change Recovery
    with tab_recovery:
        st.subheader("🛡️ TRIPWISE Feature 2: What-If Disruption & Minimal-Change Recovery Simulator")
        st.caption(
            "Simulate real-world travel shocks while preserving locked commitments and maximizing Itinerary Preservation Rate (IPR)."
        )
        all_act_names = [
            act.place_name for d in result["itinerary_output"].days for act in d.activities
        ]
        with st.form("disruption_sim_form"):
            dcol1, dcol2 = st.columns(2)
            with dcol1:
                scen_type = st.selectbox(
                    "Disruption Scenario",
                    [
                        "heavy_rainfall",
                        "transport_price_surge",
                        "attraction_closure",
                        "reduced_budget",
                        "group_size_change",
                    ],
                )
                severity_val = st.number_input(
                    "Severity Parameter (e.g. 0.20 = +20% surge, or new budget ₹, or new group size)",
                    value=0.20,
                    step=0.05,
                )
            with dcol2:
                locked_acts = st.multiselect(
                    "Locked / Completed Commitments (Protected from change)",
                    options=all_act_names,
                    default=all_act_names[:1] if all_act_names else [],
                )
                target_attr = st.text_input(
                    "Closed Attraction Name (for attraction_closure)",
                    placeholder="Optional — leave blank to target Day 1 Afternoon",
                )
            sim_btn = st.form_submit_button("⚡ Simulate Disruption & Run Minimal-Change Recovery")

        if sim_btn:
            scenario = DisruptionScenario(
                scenario_type=scen_type,
                severity_value=float(severity_val),
                target_name=target_attr.strip(),
                locked_activity_names=locked_acts,
            )
            recovered_plan = recover_from_disruption(result, scenario)
            st.session_state["travel_plan"] = recovered_plan
            st.rerun()

        rec_rep = result.get("recovery_report")
        if rec_rep:
            st.success(rec_rep.recovery_summary)
            r1, r2, r3 = st.columns(3)
            r1.metric("Itinerary Preservation Rate (IPR)", f"{rec_rep.itinerary_preservation_rate:.1f}%")
            r2.metric("Recovered Total Cost", f"₹{rec_rep.recovered_total_cost:,.0f}")
            r3.metric("Within Spendable Budget", "Yes" if rec_rep.within_budget_after_recovery else "No")

            if rec_rep.actions_taken:
                st.markdown("#### Minimal-Change Recovery Log")
                act_rows = [
                    {
                        "Day": a.day,
                        "Replaced Stop": a.original_activity,
                        "New Alternative": a.replacement_activity,
                        "Cost Delta (₹)": f"{a.cost_delta:+,.2f}",
                        "Justification": a.reason,
                    }
                    for a in rec_rep.actions_taken
                ]
                st.dataframe(pd.DataFrame(act_rows), width="stretch", hide_index=True)

    # TAB 5: Transportation, Accommodation & Weather
    with tab_stay_travel:
        trans = result["transport_output"]
        accom = result["accommodation_output"]
        dest_out = result["destination_output"]
        weather = result["weather_output"]

        st.subheader("🚆 Transportation Options")
        for idx, opt in enumerate(trans.options):
            badge = " ⭐ Recommended" if idx == trans.recommended_option_index else ""
            with st.container(border=True):
                st.markdown(f"**{opt.mode} — {opt.operator_or_route}**{badge}")
                st.write(
                    f"⏱️ Duration: **{opt.estimated_duration}** | "
                    f"💵 Est. Total: **₹{opt.estimated_total_cost:,.0f}** ({opt.data_source})"
                )
                st.write(opt.pros)

        st.subheader("🏨 Accommodation Recommendations")
        for idx, stay in enumerate(accom.options):
            badge = " ⭐ Recommended" if idx == accom.recommended_option_index else ""
            with st.container(border=True):
                st.markdown(f"**{stay.name}** ({stay.category} • {stay.area}){badge}")
                st.write(
                    f"🌙 Per Night: **₹{stay.estimated_cost_per_night:,.0f}** | "
                    f"💵 Total Stay: **₹{stay.estimated_total_cost:,.0f}** ({stay.data_source})"
                )

        st.subheader("🌦️ Weather & Indoor Backups")
        st.write(f"**Conditions ({weather.data_source}):** {weather.expected_condition} ({weather.temperature_range_c})")
        st.info(weather.travel_advisory)