from smolagents import CodeAgent, LiteLLMModel, tool
import requests
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
import os

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- SETTINGS ---
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")  # Get API key from OpenWeatherMap
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")  # Not your regular password!
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL")
COLD_ALERT_THRESHOLD = float(os.getenv("COLD_ALERT_THRESHOLD", "-15"))  # Temperature (°C) that triggers alert

if not OPENWEATHER_API_KEY:
    raise ValueError("OPENWEATHER_API_KEY environment variable is required!")
if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
    raise ValueError("Gmail configuration required!")
if not RECIPIENT_EMAIL:
    raise ValueError("RECIPIENT_EMAIL environment variable is required!")

# --- TOOLS ---

@tool
def get_tampere_temperature() -> float:
    """
    Fetches current temperature in Tampere in Celsius.
    Returns:
        Temperature in Celsius.
    """
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": "Tampere,FI",
        "appid": OPENWEATHER_API_KEY,
        "units": "metric"
    }
    response = requests.get(url, params=params)
    data = response.json()
    return data["main"]["temp"]


@tool
def get_tampere_forecast() -> str:
    """
    Fetches 5-day weather forecast for Tampere.
    Returns:
        Daily forecast with weekdays: date, weekday, min/max temperature.
    """
    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {
        "q": "Tampere,FI",
        "appid": OPENWEATHER_API_KEY,
        "units": "metric"
    }
    response = requests.get(url, params=params)
    response.raise_for_status()  # Check HTTP errors
    data = response.json()
    
    # English weekdays
    weekdays_en = {
        0: "Monday", 1: "Tuesday", 2: "Wednesday", 
        3: "Thursday", 4: "Friday", 5: "Saturday", 6: "Sunday"
    }
    
    # Group by day
    daily = {}
    for item in data["list"]:
        date = item["dt_txt"].split(" ")[0]
        temp = item["main"]["temp"]
        
        if date not in daily:
            daily[date] = {"min": temp, "max": temp}
        else:
            daily[date]["min"] = min(daily[date]["min"], temp)
            daily[date]["max"] = max(daily[date]["max"], temp)
    
    # Format for output with weekdays and fancy formatting
    result = "📅 TAMPERE WEATHER FORECAST\n"
    result += "═" * 50 + "\n\n"
    
    for date, temps in list(daily.items())[:5]:
        # Get weekday name
        date_obj = datetime.strptime(date, "%Y-%m-%d")
        weekday = weekdays_en[date_obj.weekday()]
        
        # Add visual indicators for temperature ranges
        if temps['min'] < -15:
            icon = "🥶"
        elif temps['min'] < -10:
            icon = "❄️"
        elif temps['min'] < 0:
            icon = "🌡️"
        else:
            icon = "☀️"
        
        result += f"{icon} {date} ({weekday})\n"
        result += f"   Min: {temps['min']:>6.1f}°C  │  Max: {temps['max']:>6.1f}°C\n\n"
    
    result += "═" * 50 + "\n"
    
    print(f"[get_tampere_forecast] Formatted forecast with weekdays")
    return result


@tool
def send_weather_alert_email(subject: str, message: str) -> str:
    """
    Sends weather alert email.
    
    Args:
        subject: Email subject.
        message: Email content.
    
    Returns:
        Confirmation message.
    """
    msg = MIMEText(message)
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = RECIPIENT_EMAIL
    
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.send_message(msg)
    
    return f"Email sent to {RECIPIENT_EMAIL}"


@tool
def check_and_alert_if_extreme_cold() -> str:
    """
    Checks Tampere weather and sends alert
    ONLY if temperature is below -15°C (or the configured COLD_ALERT_THRESHOLD).
    
    Returns:
        Weather report and possible alert.
    """
    # Fetch current temperature
    current_url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": "Tampere,FI", "appid": OPENWEATHER_API_KEY, "units": "metric"}
    current_temp = requests.get(current_url, params=params).json()["main"]["temp"]
    
    # Fetch forecast
    forecast_url = "https://api.openweathermap.org/data/2.5/forecast"
    forecast_data = requests.get(forecast_url, params=params).json()
    
    # Group by day
    daily = {}
    for item in forecast_data["list"]:
        date = item["dt_txt"].split(" ")[0]
        temp = item["main"]["temp"]
        
        if date not in daily:
            daily[date] = {"min": temp, "max": temp}
        else:
            daily[date]["min"] = min(daily[date]["min"], temp)
            daily[date]["max"] = max(daily[date]["max"], temp)
    
    # Compile report
    report = f"📍 Tampere - Temperature Report\n\n"
    report += f"🌡️  Current temperature: {current_temp:.1f}°C"
    
    # Highlight if current temperature below threshold
    if current_temp < COLD_ALERT_THRESHOLD:
        report += f" ⚠️ BELOW {COLD_ALERT_THRESHOLD}°C!\n"
    else:
        report += "\n"
    
    report += f"\n📅 Forecast for next days:\n"
    
    # Check if any day is below threshold
    has_extreme_cold = current_temp < COLD_ALERT_THRESHOLD
    
    for date, temps in list(daily.items())[:5]:
        min_temp = temps['min']
        max_temp = temps['max']
        
        # Highlight if min temperature below threshold
        if min_temp < COLD_ALERT_THRESHOLD:
            report += f"  ⚠️ {date}: {min_temp:.1f}°C ... {max_temp:.1f}°C (BELOW {COLD_ALERT_THRESHOLD}°C!)\n"
            has_extreme_cold = True
        else:
            report += f"  ✓ {date}: {min_temp:.1f}°C ... {max_temp:.1f}°C\n"
    
    # CHECK WITH CONDITIONAL - not agent's decision
    if has_extreme_cold:
        # Find absolute minimum
        all_mins = [temps['min'] for temps in daily.values()]
        absolute_min = min([current_temp] + all_mins)
        
        send_weather_alert_email(
            subject="🥶 Cold Weather Alert Tampere!",
            message=f"Alert: Extremely cold!\n\nMinimum temperature: {absolute_min:.1f}°C\n\n{report}\n\nDress warmly!"
        )
        report += f"\n📧 Email alert sent to {RECIPIENT_EMAIL}"
        return report
    else:
        report += f"\n✅ No alert - all temperatures above {COLD_ALERT_THRESHOLD}°C"
        return report

# --- AGENT ---

if __name__ == "__main__":
    model = LiteLLMModel(model_id="ollama/qwen2.5:14b")

    # agent = CodeAgent(
    #     tools=[check_and_alert_if_extreme_cold],
    #     model=model
    # )

    # result = agent.run("Check Tampere weather and alert if necessary.")

    agent = CodeAgent(
        tools=[get_tampere_temperature, get_tampere_forecast, send_weather_alert_email],
        model=model
    )

    result = agent.run("""
    Check the current temperature in Tampere and the forecast for the upcoming days.

    Send an email alert ONLY IF:
    - The current temperature is below -15°C (less than COLD_ALERT_THRESHOLD)
    - OR any day in the forecast has a minimum temperature below -15°C (less than COLD_ALERT_THRESHOLD)
    
    If ANY temperature is below -15°C (or configured threshold), create a FANCY formatted email with:
    
    Subject: Use emojis and make it attention-grabbing (e.g., "🥶❄️ COLD WEATHER ALERT - Tampere")
    
    Body should include:
    ═══════════════════════════════════════
    ❄️ COLD WEATHER ALERT - TAMPERE
    ═══════════════════════════════════════
    
    🌡️ CURRENT CONDITIONS:
    Temperature: [current temp]°C
    Status: ⚠️ BELOW THRESHOLD
    
    📅 5-DAY FORECAST:
    [Include the formatted forecast with weekdays, dates, and temperature icons]
    
    ⚠️ SAFETY RECOMMENDATIONS:
    • Dress in multiple layers
    • Protect exposed skin
    • Limit time outdoors
    • Check on elderly neighbors
    • Ensure proper heating
    
    ═══════════════════════════════════════
    Stay safe and warm! 🧥🔥
    
    If NO temperature is below -15°C (or configured threshold), DO NOT send an email.
    Just return the current temperature and forecast as the final answer.
    """)


    print(result)