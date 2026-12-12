
from flask import Flask, render_template, request
import requests

application = Flask(__name__)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def get_weather(city):
    # Convert the city name into latitude and longitude.
    response = requests.get(GEOCODING_URL, params={
        "name": city,
        "count": 1,
        "language": "en"
    }, timeout=10)

    response.raise_for_status()
    locations = response.json().get("results", [])

    if not locations:
        return None

    location = locations[0]

    # Retrieve current weather and a three-day forecast.
    response = requests.get(WEATHER_URL, params={
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "current": "temperature_2m,relative_humidity_2m",
        "daily": "temperature_2m_max,temperature_2m_min",
        "temperature_unit": "fahrenheit",
        "timezone": "auto",
        "forecast_days": 3
    }, timeout=10)

    response.raise_for_status()

    data = response.json()
    current = data["current"]
    daily = data["daily"]

    return {
        "location": ", ".join(dict.fromkeys(
            location[key] for key in ("name", "admin1", "country")
            if location.get(key)
        )),
        "temperature": current["temperature_2m"],
        "humidity": current["relative_humidity_2m"],
        "forecast": [
            {"date": date, "high": high, "low": low}
            for date, high, low in zip(
                daily["time"],
                daily["temperature_2m_max"],
                daily["temperature_2m_min"]
            )
        ]
    }


@application.route("/")
def home():
    city = request.args.get("city", "").strip()
    weather = None
    error = None

    if city:
        try:
            weather = get_weather(city)

            if weather is None:
                error = "City not found. Please try another city."

        except (requests.RequestException, KeyError, ValueError, TypeError):
            error = "Weather data is unavailable. Please try again later."

    return render_template(
        "index.html",
        city=city,
        weather=weather,
        error=error
    )


@application.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    application.run()
