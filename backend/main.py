import hashlib
import json
import os
from typing import Any, Dict

from services.live_apis import convert_currency
from services.rag_service import retrieve_travel_context
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from backend.security import api_rate_limiter, plan_cache
from database.storage import list_recent_trips, save_trip_plan
from database.user_store import (
    create_user,
    get_user_by_email,
    get_user_preferences,
    save_user_preferences,
)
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


class RegisterPayload(BaseModel):
    email: str
    full_name: str
    password: str


class LoginPayload(BaseModel):
    email: str
    password: str


class PreferencesPayload(BaseModel):
    preferences: Dict[str, Any]


@app.get("/")
def serve_frontend():
    index_path = os.path.join("frontend", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"status": "ok", "message": "TRIPWISE API running. Add frontend/index.html to load UI."}


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "tripwise-multi-agent-planner", "version": "2.0.0"}


@app.post("/api/auth/register")
def register_user(payload: RegisterPayload):
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")
    if get_user_by_email(payload.email):
        raise HTTPException(status_code=409, detail="Email is already registered.")
    user = create_user(payload.email, payload.full_name, hash_password(payload.password))
    token = create_access_token(user["id"], user["email"])
    return {"access_token": token, "token_type": "bearer", "user": user}


@app.post("/api/auth/login")
def login_user(payload: LoginPayload):
    user = get_user_by_email(payload.email)
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_access_token(user["id"], user["email"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user["id"], "email": user["email"], "full_name": user["full_name"]},
    }


@app.get("/api/auth/me")
def get_me(current_user: Dict[str, Any] = Depends(get_current_user)):
    return {
        "user": current_user,
        "preferences": get_user_preferences(current_user["id"]),
    }


@app.put("/api/auth/preferences")
def update_preferences(
    payload: PreferencesPayload,
    current_user: Dict[str, Any] = Depends(get_current_user),
):
    save_user_preferences(current_user["id"], payload.preferences)
    return {"status": "saved", "preferences": payload.preferences}


@app.post("/api/plan")
def create_travel_plan(request: TripRequest, http_request: Request):
    client_ip = http_request.client.host if http_request.client else "local"
    if not api_rate_limiter.allow(client_ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please wait a minute.")

    cache_key = hashlib.sha256(
        json.dumps(request.model_dump(), sort_keys=True).encode("utf-8")
    ).hexdigest()
    cached = plan_cache.get(cache_key)
    if cached:
        return cached

    try:
        result = run_multi_agent_planner(request)
        trip_id = save_trip_plan(result)
        encoded = jsonable_encoder(result)
        encoded["trip_id"] = trip_id
        plan_cache.set(cache_key, encoded)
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


@app.get("/api/rag/search")
def search_travel_knowledge(query: str, top_k: int = 2):
    return {"query": query, "results": retrieve_travel_context(query=query, top_k=top_k)}


@app.get("/api/fx")
def convert_trip_currency(amount: float, from_curr: str = "INR", to_curr: str = "USD"):
    result = convert_currency(amount=amount, from_curr=from_curr, to_curr=to_curr)
    if not result:
        raise HTTPException(
            status_code=503,
            detail="Live currency conversion unavailable (set EXCHANGERATE_API_KEY in .env).",
        )
    return result