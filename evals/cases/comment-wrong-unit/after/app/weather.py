from weather_sdk import Client

# Seconds to wait for the weather service before showing the last known forecast.
WEATHER_TIMEOUT = 5000

client = Client(timeout_ms=WEATHER_TIMEOUT, retries=1)


def fetch_forecast(city):
    return client.forecast(city=city, units="metric").to_dict()
