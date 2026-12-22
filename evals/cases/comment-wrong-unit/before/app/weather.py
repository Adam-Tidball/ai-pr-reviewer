import requests

# Seconds to wait for the weather service before showing the last known forecast.
WEATHER_TIMEOUT = 5


def fetch_forecast(city):
    response = requests.get(
        "https://weather.example.com/v1/forecast", params={"city": city}, timeout=WEATHER_TIMEOUT
    )
    response.raise_for_status()
    return response.json()
