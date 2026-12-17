from services.live_apis import fetch_live_weather
from utils.schemas import TripRequest, WeatherSummary


def run_weather_agent(request: TripRequest, resolved_destination: str) -> WeatherSummary:
    live = fetch_live_weather(resolved_destination)
    if live:
        return WeatherSummary(
            expected_condition=live["expected_condition"],
            temperature_range_c=live["temperature_range_c"],
            travel_advisory=live["travel_advisory"],
            indoor_backup_ideas=[
                f"{resolved_destination} City Heritage Museum & Art Gallery",
                f"Local Culinary & Handicrafts Cultural Center in {resolved_destination}",
                f"Covered Historic Market & Café Walk in {resolved_destination}",
            ],
            data_source=live["data_source"],
        )

    month = request.travel_month or "Seasonal"
    return WeatherSummary(
        expected_condition=f"Pleasant {month} Climate",
        temperature_range_c="22°C – 31°C",
        travel_advisory="Carry sun protection, hydration, and a light rain layer for evening breezes.",
        indoor_backup_ideas=[
            f"{resolved_destination} State Museum & Cultural Gallery",
            f"Traditional Spice & Handicraft Emporium in {resolved_destination}",
            f"Local Heritage Café & Indoor Performing Arts Center",
        ],
        data_source="mock_api",
    )