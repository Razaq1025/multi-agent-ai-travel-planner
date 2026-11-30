import os
from typing import Any, Dict
from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from database.storage import list_recent_trips, save_trip_plan
from services.disruption_recovery import recover_from_disruption
from services.langgraph_planner import run_multi_agent_planner
from utils.schemas import (
    AccommodationAgentOutput,
    BudgetAllocation,
    DisruptionScenario,
    ItineraryAgentOutput,
    TransportAgentOutput,
    TripRequest,
    WeatherSummary,
)


app = FastAPI(
    title="TRIPWISE Multi-Agent AI Travel Planner API",
    description=(
        "Travel Resilience, Intelligent Preference Negotiation and Adaptive Scheduling Engine "
        "powered by LangGraph, Google Gemini, Deterministic Budget Intervals, and Google OR-Tools."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RecoveryRequestPayload(BaseModel):
    plan: Dict[str, Any]
    scenario: DisruptionScenario


@app.get("/")
def serve_frontend():
    index_path = os.path.join("frontend", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"status": "ok", "message": "TRIPWISE API running. Add frontend/index.html to load UI."}


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "tripwise-multi-agent-planner", "version": "2.0.0"}


@app.post("/api/plan")
def create_travel_plan(request: TripRequest):
    try:
        result = run_multi_agent_planner(request)
        trip_id = save_trip_plan(result)
        encoded = jsonable_encoder(result)
        encoded["trip_id"] = trip_id
        return encoded
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/recover")
def simulate_disruption_recovery(payload: RecoveryRequestPayload):
    try:
        raw = payload.plan
        plan_hydrated = dict(raw)
        plan_hydrated["request"] = TripRequest.model_validate(raw["request"])
        plan_hydrated["budget_allocation"] = BudgetAllocation.model_validate(raw["budget_allocation"])
        plan_hydrated["transport_output"] = TransportAgentOutput.model_validate(raw["transport_output"])
        plan_hydrated["accommodation_output"] = AccommodationAgentOutput.model_validate(raw["accommodation_output"])
        plan_hydrated["itinerary_output"] = ItineraryAgentOutput.model_validate(raw["itinerary_output"])
        if raw.get("weather_output"):
            plan_hydrated["weather_output"] = WeatherSummary.model_validate(raw["weather_output"])

        recovered = recover_from_disruption(plan_hydrated, payload.scenario)
        return jsonable_encoder(recovered)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/trips")
def get_saved_trips(limit: int = 10):
    return {"trips": list_recent_trips(limit=limit)}