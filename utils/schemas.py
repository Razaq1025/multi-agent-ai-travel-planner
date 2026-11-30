from typing import List, Literal, Optional
from pydantic import BaseModel, Field


DataSourceType = Literal[
    "deterministic_calculation",
    "ai_estimated",
    "mock_api",
    "live_api"
]


class TripRequest(BaseModel):
    starting_location: str = Field(..., min_length=2)
    destination: Optional[str] = Field(default=None)
    days: int = Field(..., ge=1, le=30)
    travellers: int = Field(..., ge=1, le=20)
    total_budget: float = Field(..., gt=0)
    interests: List[str] = Field(default_factory=list)
    transport_preference: str = Field(default="Any")
    accommodation_preference: str = Field(default="Mid-range")
    travel_month: Optional[str] = Field(default=None)
    dietary_preferences: str = Field(default="No restrictions")
    additional_notes: str = Field(default="")
    traveler_profiles: List["TravelerProfile"] = Field(default_factory=list)


class BudgetCategory(BaseModel):
    category: str
    allocated_amount: float
    percentage: float
    per_person_amount: float
    notes: str


class BudgetAllocation(BaseModel):
    total_budget: float
    currency: str = "INR"
    categories: List[BudgetCategory]
    is_feasible: bool
    warnings: List[str] = Field(default_factory=list)
    data_source: DataSourceType = "deterministic_calculation"


class DestinationRecommendation(BaseModel):
    name: str
    region_or_country: str
    why_it_fits: str
    best_for: List[str]
    estimated_daily_cost_per_person: float


class DestinationAgentOutput(BaseModel):
    primary_destination: DestinationRecommendation
    alternatives: List[DestinationRecommendation]
    data_source: DataSourceType = "ai_estimated"


class TransportOption(BaseModel):
    mode: str
    operator_or_route: str
    estimated_duration: str
    estimated_total_cost: float
    pros: str
    data_source: DataSourceType = "ai_estimated"


class AccommodationOption(BaseModel):
    name: str
    category: str
    area: str
    estimated_cost_per_night: float
    estimated_total_cost: float
    highlights: List[str]
    data_source: DataSourceType = "ai_estimated"


class ActivityItem(BaseModel):
    time_slot: Literal["Morning", "Afternoon", "Evening"]
    place_name: str
    area: str
    description: str
    estimated_duration_hours: float
    estimated_cost_total: float


class DayItinerary(BaseModel):
    day: int
    theme: str
    area_focus: str
    activities: List[ActivityItem]
    recommended_restaurants: List[str]
    estimated_day_cost: float


class WeatherSummary(BaseModel):
    expected_condition: str
    temperature_range_c: str
    travel_advisory: str
    indoor_backup_ideas: List[str]
    data_source: DataSourceType = "ai_estimated"


class ReviewReport(BaseModel):
    is_approved: bool
    budget_status: str
    schedule_status: str
    issues_found: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)


class TransportAgentOutput(BaseModel):
    options: List[TransportOption]
    recommended_option_index: int = Field(default=0, ge=0)
    data_source: DataSourceType = "ai_estimated"


class AccommodationAgentOutput(BaseModel):
    options: List[AccommodationOption]
    recommended_option_index: int = Field(default=0, ge=0)
    data_source: DataSourceType = "ai_estimated"


class ItineraryAgentOutput(BaseModel):
    days: List[DayItinerary]
    overall_tips: List[str] = Field(default_factory=list)
    data_source: DataSourceType = "ai_estimated"


# --- TRIPWISE RESEARCH EXTENSION SCHEMAS ---


class TravelerProfile(BaseModel):
    name: str = Field(..., min_length=1)
    weight: float = Field(default=1.0, gt=0.0)
    interests: List[str] = Field(default_factory=list)
    restrictions: List[str] = Field(default_factory=list)
    vetoed_tags: List[str] = Field(default_factory=list)


class CandidateActivity(BaseModel):
    name: str
    category: str
    tags: List[str] = Field(default_factory=list)
    estimated_cost_per_person: float = Field(default=500.0, ge=0.0)


class CandidatePoolOutput(BaseModel):
    candidates: List[CandidateActivity]


class NegotiatedActivityScore(BaseModel):
    activity_name: str
    category: str
    is_vetoed: bool = False
    vetoed_by: List[str] = Field(default_factory=list)
    individual_scores: dict[str, float] = Field(default_factory=dict)
    consensus_score: float = 0.0
    explanation: str = ""


class GroupNegotiationReport(BaseModel):
    traveler_count: int
    conflicting_interests: List[str] = Field(default_factory=list)
    active_vetoes: List[str] = Field(default_factory=list)
    ranked_activities: List[NegotiatedActivityScore] = Field(default_factory=list)
    vetoed_activities: List[NegotiatedActivityScore] = Field(default_factory=list)
    individual_satisfaction: dict[str, float] = Field(default_factory=dict)
    jains_fairness_index: float = 1.0
    negotiation_summary: str = ""
    data_source: DataSourceType = "deterministic_calculation"


class CategoryUncertainty(BaseModel):
    category: str
    min_cost: float
    expected_cost: float
    max_cost: float
    volatility_pct: float


class UncertaintyBudgetReport(BaseModel):
    total_budget: float
    spendable_budget: float
    emergency_reserve: float
    total_min_cost: float
    total_expected_cost: float
    total_max_cost: float
    expected_buffer: float
    worst_case_overrun: float
    risk_level: Literal["LOW", "MODERATE", "HIGH"]
    category_intervals: List[CategoryUncertainty] = Field(default_factory=list)
    mitigation_suggestions: List[str] = Field(default_factory=list)
    data_source: DataSourceType = "deterministic_calculation"


class DisruptionScenario(BaseModel):
    scenario_type: Literal[
        "heavy_rainfall",
        "transport_price_surge",
        "attraction_closure",
        "reduced_budget",
        "group_size_change",
    ]
    severity_value: float = Field(
        default=0.20,
        description="e.g., 0.20 for +20% transport surge, new budget amount, or new group size",
    )
    target_name: str = Field(
        default="",
        description="Optional closed attraction name or affected day identifier",
    )
    locked_activity_names: List[str] = Field(default_factory=list)


class RecoveryActionLog(BaseModel):
    day: int
    original_activity: str
    replacement_activity: str
    reason: str
    cost_delta: float


class RecoveryReport(BaseModel):
    scenario_type: str
    affected_items: List[str] = Field(default_factory=list)
    preserved_items: List[str] = Field(default_factory=list)
    itinerary_preservation_rate: float
    original_total_cost: float
    recovered_total_cost: float
    within_budget_after_recovery: bool
    actions_taken: List[RecoveryActionLog] = Field(default_factory=list)
    recovery_summary: str = ""
