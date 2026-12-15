
from unittest.mock import Mock, patch
import requests
from application import application


def test_homepage():
    client = application.test_client()
    response = client.get("/")

    assert response.status_code == 200
    assert b"Weather Dashboard" in response.data


def test_health():
    client = application.test_client()
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


@patch("application.requests.get")
def test_valid_city(mock_get):
    # Simulate the two API responses without making real network calls.

    geocoding = Mock()
    geocoding.json.return_value = {
        "results": [{
            "name": "Boston",
            "country": "United States",
            "latitude": 42.36,
            "longitude": -71.06
        }]
    }

    forecast = Mock()
    forecast.json.return_value = {
        "current": {
            "temperature_2m": 45,
            "relative_humidity_2m": 60
        },
        "daily": {
            "time": [
                "2026-12-12",
                "2026-12-13",
                "2026-12-14"
            ],
            "temperature_2m_max": [48, 50, 52],
            "temperature_2m_min": [32, 35, 37]
        }
    }

    mock_get.side_effect = [geocoding, forecast]

    client = application.test_client()
    response = client.get("/?city=Boston")

    assert response.status_code == 200
    assert b"Boston, United States" in response.data
    assert b"45&deg;F" in response.data
    assert b"7.2&deg;C" in response.data
    assert b"Humidity: 60%" in response.data
    assert b"2026-12-14" in response.data
    assert b"High: 52&deg;F" in response.data
    assert mock_get.call_count == 2


@patch("application.requests.get")
def test_invalid_city(mock_get):
    mock_get.return_value.json.return_value = {
        "results": []
    }

    client = application.test_client()
    response = client.get("/?city=notarealcity")

    assert b"City not found" in response.data
    assert mock_get.call_count == 1


@patch("application.requests.get")
def test_api_failure(mock_get):
    mock_get.side_effect = requests.Timeout()

    client = application.test_client()
    response = client.get("/?city=Boston")

    assert b"Weather data is unavailable" in response.data
