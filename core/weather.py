import json
from urllib.request import urlopen
from urllib.parse import urlencode

def weather_report():
    params = {
        "latitude": -26.15,
        "longitude": 27.95,
        "current": "temperature_2m",
        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_probability_max"
        ),
        "timezone": "Africa/Johannesburg",
        "forecast_days": 1
    }

    url = (
        "https://api.open-meteo.com/v1/forecast?"
        + urlencode(params)
    )

    try:
        with urlopen(url, timeout=10) as response:
            data = json.load(response)

        temp = data["current"]["temperature_2m"]
        high = data["daily"]["temperature_2m_max"][0]
        low = data["daily"]["temperature_2m_min"][0]
        rain = data["daily"]["precipitation_probability_max"][0]

        message = (
            f"Sir, I have reviewed today's weather forecast. "
            f"The current temperature is {temp:.0f} degrees Celsius. "
            f"Today's expected maximum is {high:.0f} degrees, "
            f"with a minimum of {low:.0f}. "
            f"The maximum probability of precipitation is {rain} percent. "
        )

        if rain >= 60:
            message += "I recommend keeping an umbrella nearby, sir. "
        elif high >= 30:
            message += "I recommend staying hydrated throughout the day. "
        elif low <= 10:
            message += "You may wish to dress warmly, sir. "
        else:
            message += "Conditions appear reasonably comfortable. "

        return message

    except Exception:
        return (
            "My apologies, sir. "
            "Live weather intelligence is currently unavailable."
        )
