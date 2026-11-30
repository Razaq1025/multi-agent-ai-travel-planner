from typing import Any, Dict
from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

from database.storage import list_recent_trips, save_trip_plan
from services.disruption_recovery import recover_from_disruption
from services.langgraph_planner import run_multi_agent_planner
from utils.schemas import DisruptionScenario, TripRequest


app = FastAPI(
    title="TRIPWISE Multi-Agent AI Travel Planner API",
    description=(
        "Travel Resilience, Intelligent Preference Negotiation and Adaptive Scheduling Engine "
        "powered by LangGraph, Google Gemini, Deterministic Budget Intervals, and Google OR-Tools."
    ),
    version="2.0.0",
)


class RecoveryRequestPayload(BaseModel):
    plan: Dict[str, Any]
    scenario: DisruptionScenario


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
        req_obj = TripRequest.model_validate(payload.plan["request"])
        plan_copy = dict(payload.plan)
        plan_copy["request"] = req_obj
        recovered = recover_from_disruption(plan_copy, payload.scenario)
        return jsonable_encoder(recovered)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/trips")
def get_saved_trips(limit: int = 10):
    return {"trips": list_recent_trips(limit=limit)}