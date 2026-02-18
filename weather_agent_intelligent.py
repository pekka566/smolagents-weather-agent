from smolagents import CodeAgent, LiteLLMModel, tool
import requests
import smtplib
from email.mime.text import MIMEText
from datetime import datetime
import json
import os
import logging
import time

# Load environment variables from .env file if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # python-dotenv not installed, use system environment variables
    pass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('weather_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# --- SETTINGS ---
# Configure via environment variables - DO NOT hardcode API keys!
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL")
COLD_ALERT_THRESHOLD = float(os.getenv("COLD_ALERT_THRESHOLD", "-15"))  # Temperature threshold in Celsius
LOG_FILE = "weather_log.json"

# Gemini API key for LiteLLM
os.environ["GEMINI_API_KEY"] = os.getenv("GEMINI_API_KEY", "")

# Validate required configuration
if not OPENWEATHER_API_KEY:
    raise ValueError("OPENWEATHER_API_KEY environment variable is required!")
if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
    raise ValueError("Gmail configuration (GMAIL_ADDRESS, GMAIL_APP_PASSWORD) is required!")
if not RECIPIENT_EMAIL:
    raise ValueError("RECIPIENT_EMAIL environment variable is required!")

logger.info("=" * 80)
logger.info("Weather Agent Intelligent - Starting")
logger.info(f"Cold alert threshold: {COLD_ALERT_THRESHOLD}°C")
logger.info(f"Log file: {LOG_FILE}")
logger.info("=" * 80)

# Track whether alert was actually sent in this execution
_alert_sent_in_this_run = False

# --- TOOLS ---

@tool
def get_current_weather() -> dict:
    """
    Fetches current weather in Tampere with full details.
    
    Returns:
        Dictionary with: temperature, feels_like, wind_speed, humidity, description, cloudiness.
    """
    logger.info("[TOOL] get_current_weather - Fetching current weather data...")
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": "Tampere,FI", "appid": OPENWEATHER_API_KEY, "units": "metric"}
    data = requests.get(url, params=params).json()
    
    result = {
        "temperature": data["main"]["temp"],
        "feels_like": data["main"]["feels_like"],
        "wind_speed_ms": data["wind"]["speed"],
        "humidity": data["main"]["humidity"],
        "description": data["weather"][0]["description"],
        "cloudiness_percent": data["clouds"]["all"]
    }
    logger.info(f"[TOOL] get_current_weather - Result: {result['temperature']:.1f}°C, feels like {result['feels_like']:.1f}°C, {result['description']}")
    return result


@tool
def get_forecast() -> list:
    """
    Fetches 5-day weather forecast for Tampere.
    
    Returns:
        List of daily forecasts with: date, weekday_en, min_temp, max_temp, min_feels_like, max_feels_like, max_wind.
    """
    logger.info("[TOOL] get_forecast - Fetching 5-day forecast...")
    url = "https://api.openweathermap.org/data/2.5/forecast"
    params = {"q": "Tampere,FI", "appid": OPENWEATHER_API_KEY, "units": "metric"}
    data = requests.get(url, params=params).json()
    
    # English weekdays
    weekdays_en = {
        0: "Monday",
        1: "Tuesday", 
        2: "Wednesday",
        3: "Thursday",
        4: "Friday",
        5: "Saturday",
        6: "Sunday"
    }
    
    daily = {}
    for item in data["list"]:
        date = item["dt_txt"].split(" ")[0]
        temp = item["main"]["temp"]
        feels = item["main"]["feels_like"]
        wind = item["wind"]["speed"]
        
        if date not in daily:
            daily[date] = {
                "min_temp": temp, "max_temp": temp,
                "min_feels_like": feels, "max_feels_like": feels,
                "max_wind": wind
            }
        else:
            daily[date]["min_temp"] = min(daily[date]["min_temp"], temp)
            daily[date]["max_temp"] = max(daily[date]["max_temp"], temp)
            daily[date]["min_feels_like"] = min(daily[date]["min_feels_like"], feels)
            daily[date]["max_feels_like"] = max(daily[date]["max_feels_like"], feels)
            daily[date]["max_wind"] = max(daily[date]["max_wind"], wind)
    
    result = []
    for date, values in list(daily.items())[:5]:
        # Add English weekday
        date_obj = datetime.strptime(date, "%Y-%m-%d")
        weekday_en = weekdays_en[date_obj.weekday()]
        result.append({"date": date, "weekday_en": weekday_en, **values})
    
    logger.info(f"[TOOL] get_forecast - Retrieved forecast for {len(result)} days")
    for day in result:
        logger.info(f"  {day['date']} ({day['weekday_en']}): {day['min_temp']:.1f}°C to {day['max_temp']:.1f}°C")
    
    return result


@tool
def calculate_wind_chill(temperature: float, wind_speed: float) -> float:
    """
    Calculates wind chill (feels-like temperature in cold and windy conditions).
    
    Args:
        temperature: Temperature in Celsius.
        wind_speed: Wind speed in m/s.
    
    Returns:
        Wind chill temperature in Celsius.
    """
    logger.info(f"[TOOL] calculate_wind_chill - Temp: {temperature}°C, Wind: {wind_speed} m/s")
    if temperature > 10 or wind_speed < 1.3:
        logger.info(f"[TOOL] calculate_wind_chill - Conditions not met for calculation, returning {temperature}°C")
        return temperature
    
    wind_kmh = wind_speed * 3.6
    chill = 13.12 + 0.6215 * temperature - 11.37 * (wind_kmh ** 0.16) + 0.3965 * temperature * (wind_kmh ** 0.16)
    result = round(chill, 1)
    logger.info(f"[TOOL] calculate_wind_chill - Calculated wind chill: {result}°C")
    return result


@tool
def get_weekday_english(date_str: str) -> str:
    """
    Converts a date string (YYYY-MM-DD) to English weekday name.
    
    Args:
        date_str: Date in format YYYY-MM-DD (e.g., "2026-02-17")
    
    Returns:
        English weekday name (e.g., "Monday", "Tuesday", etc.)
    """
    from datetime import datetime
    
    weekdays_en = {
        0: "Monday",
        1: "Tuesday", 
        2: "Wednesday",
        3: "Thursday",
        4: "Friday",
        5: "Saturday",
        6: "Sunday"
    }
    
    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
    weekday_name = weekdays_en[date_obj.weekday()]
    logger.info(f"[TOOL] get_weekday_english - {date_str} -> {weekday_name}")
    return weekday_name


@tool
def format_alert_email(current_weather: dict, forecast: list, threshold: float) -> dict:
    """
    Formats a detailed, fancy English weather alert email with comprehensive information.
    
    Args:
        current_weather: Dict with temperature, feels_like, wind_speed_ms, etc.
        forecast: List of daily forecasts from get_forecast()
        threshold: Alert threshold temperature in Celsius
    
    Returns:
        Dict with 'subject' and 'body' keys for the email.
    """
    logger.info("[TOOL] format_alert_email - Formatting detailed alert email in English")
    
    # Find coldest day and critical days
    coldest_temp = min(day['min_temp'] for day in forecast)
    coldest_feels = min(day['min_feels_like'] for day in forecast)
    critical_days = [day for day in forecast if day['min_temp'] < threshold or day['min_feels_like'] < threshold]
    
    # Determine severity icons
    if coldest_temp < -20:
        severity_icon = "🚨❄️"
        severity_text = "EXTREME"
    elif coldest_temp < -15:
        severity_icon = "⚠️🥶"
        severity_text = "SEVERE"
    else:
        severity_icon = "⚠️❄️"
        severity_text = "MODERATE"
    
    # Build subject with severity
    subject = f"{severity_icon} COLD ALERT - Tampere: {coldest_temp:.1f}°C ({severity_text})"
    
    # Build fancy body
    body = "╔═══════════════════════════════════════════════════════════╗\n"
    body += f"║  {severity_icon}  COLD WEATHER ALERT - TAMPERE  {severity_icon}  ║\n"
    body += "╚═══════════════════════════════════════════════════════════╝\n\n"
    
    # Alert summary box
    body += "┌─────────────────────────────────────────────────────────┐\n"
    body += "│  📊 ALERT SUMMARY                                        │\n"
    body += "├─────────────────────────────────────────────────────────┤\n"
    body += f"│  Severity Level:      {severity_text:20s}           │\n"
    body += f"│  Alert Threshold:     {threshold}°C                            │\n"
    body += f"│  Coldest Expected:    {coldest_temp:.1f}°C                          │\n"
    body += f"│  Critical Days:       {len(critical_days)} out of {len(forecast)} days                    │\n"
    body += f"│  Duration:            Next {len(critical_days)} days below threshold       │\n"
    body += "└─────────────────────────────────────────────────────────┘\n\n"
    
    # Current conditions
    body += "═══════════════════════════════════════════════════════════\n"
    body += "🌡️  CURRENT CONDITIONS\n"
    body += "═══════════════════════════════════════════════════════════\n\n"
    
    current_temp = current_weather['temperature']
    current_feels = current_weather['feels_like']
    wind_speed = current_weather['wind_speed_ms']
    
    # Temperature with visual indicator
    temp_diff = current_temp - threshold
    if current_temp < threshold:
        temp_status = f"🔴 {temp_diff:.1f}°C BELOW THRESHOLD"
    elif current_temp < threshold + 3:
        temp_status = f"🟡 Near threshold ({temp_diff:.1f}°C above)"
    else:
        temp_status = f"🟢 Above threshold"
    
    body += f"  🌡️  Temperature:        {current_temp:>6.1f}°C  {temp_status}\n"
    body += f"  🥶  Feels Like:         {current_feels:>6.1f}°C  (wind chill effect)\n"
    body += f"  💨  Wind Speed:         {wind_speed:>6.1f} m/s\n"
    body += f"  💧  Humidity:           {current_weather.get('humidity', 'N/A'):>6}%\n"
    body += f"  ☁️  Conditions:         {current_weather.get('description', 'N/A').title()}\n"
    
    wind_chill_diff = abs(current_feels - current_temp)
    if wind_chill_diff > 3:
        body += f"\n  ⚠️  WARNING: Wind chill makes it feel {wind_chill_diff:.1f}°C colder!\n"
    
    body += "\n"
    
    # Detailed 5-day forecast
    body += "═══════════════════════════════════════════════════════════\n"
    body += "📅  DETAILED 5-DAY FORECAST\n"
    body += "═══════════════════════════════════════════════════════════\n\n"
    
    for i, day in enumerate(forecast, 1):
        # Temperature icon based on severity
        if day['min_temp'] < -20:
            day_icon = "🥶"
        elif day['min_temp'] < -15:
            day_icon = "❄️"
        elif day['min_temp'] < -10:
            day_icon = "🌡️"
        else:
            day_icon = "☁️"
        
        # Day header
        is_critical = day['min_temp'] < threshold or day['min_feels_like'] < threshold
        critical_marker = "  ⚠️ CRITICAL DAY ⚠️" if is_critical else ""
        
        body += f"─────────────────────────────────────────────────────────\n"
        body += f"{day_icon}  DAY {i}: {day['date']} ({day['weekday_en']}){critical_marker}\n"
        body += f"─────────────────────────────────────────────────────────\n"
        
        # Temperature details
        body += f"  🌡️  Temperature Range:  {day['min_temp']:>6.1f}°C  to  {day['max_temp']:>6.1f}°C\n"
        body += f"  🥶  Feels Like Range:   {day['min_feels_like']:>6.1f}°C  to  {day['max_feels_like']:>6.1f}°C\n"
        body += f"  💨  Maximum Wind:       {day['max_wind']:>6.1f} m/s\n"
        
        # Day-specific warnings
        if day['min_temp'] < -20:
            body += f"  🚨  EXTREME COLD: Life-threatening conditions!\n"
        elif day['min_temp'] < threshold:
            body += f"  ⚠️  Below threshold by {threshold - day['min_temp']:.1f}°C\n"
        
        if day['max_wind'] > 10:
            body += f"  💨  HIGH WIND: Extreme wind chill risk!\n"
        elif day['max_wind'] > 5:
            body += f"  💨  Moderate wind: Increases cold perception\n"
        
        body += "\n"
    
    # Safety recommendations section
    body += "═══════════════════════════════════════════════════════════\n"
    body += "🧥  SAFETY RECOMMENDATIONS\n"
    body += "═══════════════════════════════════════════════════════════\n\n"
    
    # Severity-based recommendations
    if coldest_temp < -20:
        body += "🚨 EXTREME COLD - IMMEDIATE ACTION REQUIRED:\n\n"
        body += "  • AVOID all outdoor activities if possible\n"
        body += "  • Exposed skin can freeze in minutes\n"
        body += "  • Emergency heating plans should be active\n"
        body += "  • Check on elderly neighbors and vulnerable people\n"
        body += "  • Keep emergency supplies ready (food, water, blankets)\n"
        body += "  • Ensure mobile phone is charged\n\n"
    
    body += "👤 PERSONAL SAFETY:\n"
    body += "  ✓ Dress in multiple insulating layers\n"
    body += "  ✓ Cover all exposed skin (face, hands, neck)\n"
    body += "  ✓ Wear insulated, waterproof boots\n"
    body += "  ✓ Limit outdoor exposure to essential activities only\n"
    body += "  ✓ Watch for frostbite signs: numbness, white/pale skin\n"
    body += "  ✓ Stay dry - wet clothing loses insulation\n\n"
    
    body += "🏠 HOME SAFETY:\n"
    body += "  ✓ Keep indoor temperature at least 18-20°C\n"
    body += "  ✓ Let faucets drip to prevent frozen pipes\n"
    body += "  ✓ Open cabinet doors under sinks for heat circulation\n"
    body += "  ✓ Check heating system is working properly\n"
    body += "  ✓ Have backup heating source ready\n"
    body += "  ✓ Seal drafts around windows and doors\n\n"
    
    body += "🚗 VEHICLE SAFETY:\n"
    body += "  ✓ Check battery charge (cold reduces capacity by 30-50%)\n"
    body += "  ✓ Verify antifreeze is rated for expected temperatures\n"
    body += "  ✓ Keep emergency kit in car (blankets, flashlight, snacks)\n"
    body += "  ✓ Allow extra time for engine warm-up\n"
    body += "  ✓ Keep fuel tank at least half full\n\n"
    
    body += "👥 COMMUNITY:\n"
    body += "  ✓ Check on elderly neighbors and family members\n"
    body += "  ✓ Bring pets indoors\n"
    body += "  ✓ Know the location of warming centers\n"
    body += "  ✓ Share this alert with vulnerable people\n\n"
    
    # Footer
    body += "═══════════════════════════════════════════════════════════\n"
    body += "📞  EMERGENCY CONTACTS\n"
    body += "═══════════════════════════════════════════════════════════\n\n"
    body += "  Emergency Services:        112\n"
    body += "  Non-urgent Health:         116 117\n"
    body += "  Electricity Emergency:     0800 8808\n\n"
    
    body += "═══════════════════════════════════════════════════════════\n"
    body += "Stay safe and warm! 🧥🔥 Monitor conditions regularly.\n"
    body += "═══════════════════════════════════════════════════════════\n"
    
    logger.info(f"[TOOL] format_alert_email - Detailed email formatted. Subject: {subject}")
    logger.info(f"[TOOL] format_alert_email - Email length: {len(body)} characters, {len(critical_days)} critical days")
    
    return {
        "subject": subject,
        "body": body
    }


@tool
def get_recent_logs() -> str:
    """
    Retrieves recent weather logs and alerts from history.
    Use this to check when the last alert was sent.
    
    Returns:
        Last 10 log entries as JSON string.
    """
    logger.info(f"[TOOL] get_recent_logs - Reading from {LOG_FILE}")
    try:
        with open(LOG_FILE, "r") as f:
            lines = f.readlines()[-10:]
        result = "".join(lines) if lines else "No previous logs found."
        logger.info(f"[TOOL] get_recent_logs - Found {len(lines)} log entries")
        return result
    except FileNotFoundError:
        logger.info("[TOOL] get_recent_logs - No log file found")
        return "No previous logs found."


@tool
def check_recent_alert(hours: int = 12) -> dict:
    """
    Checks if an alert was sent recently within the specified time window.
    
    Args:
        hours: Time window in hours to check (default: 12)
    
    Returns:
        Dictionary with: alert_sent_recently (bool), last_alert_time (str or None), hours_since_last_alert (float or None)
    """
    logger.info(f"[TOOL] check_recent_alert - Checking if alert sent in last {hours} hours")
    try:
        with open(LOG_FILE, "r") as f:
            lines = f.readlines()
        
        # Parse logs and find the most recent alert
        from datetime import datetime, timedelta
        now = datetime.now()
        last_alert_time = None
        
        for line in reversed(lines):
            try:
                entry = json.loads(line.strip())
                # Only count as alert if: 
                # 1. alert_sent is explicitly True (boolean, not string "False")
                # 2. notes don't contradict it (shouldn't say "no action" if alert was sent)
                if entry.get("alert_sent") is True:  # Explicit True check (not truthy)
                    notes = entry.get("notes", "").lower()
                    # Skip if notes indicate no actual alert was sent
                    if "no action" in notes or "no alert" in notes:
                        logger.warning(f"[TOOL] check_recent_alert - Found inconsistent entry: alert_sent=True but notes='{entry.get('notes')}' - skipping")
                        continue
                    last_alert_time = datetime.fromisoformat(entry["timestamp"])
                    break
            except (json.JSONDecodeError, KeyError):
                continue
        
        if last_alert_time is None:
            logger.info("[TOOL] check_recent_alert - No previous alerts found")
            return {
                "alert_sent_recently": False,
                "last_alert_time": None,
                "hours_since_last_alert": None
            }
        
        hours_since_last = (now - last_alert_time).total_seconds() / 3600
        alert_sent_recently = hours_since_last < hours
        
        logger.info(f"[TOOL] check_recent_alert - Last alert: {last_alert_time.isoformat()}, {hours_since_last:.1f}h ago, Recent: {alert_sent_recently}")
        
        return {
            "alert_sent_recently": alert_sent_recently,
            "last_alert_time": last_alert_time.isoformat(),
            "hours_since_last_alert": round(hours_since_last, 1)
        }
        
    except FileNotFoundError:
        logger.info("[TOOL] check_recent_alert - No log file found")
        return {
            "alert_sent_recently": False,
            "last_alert_time": None,
            "hours_since_last_alert": None
        }


@tool
def save_weather_log(temperature: float, feels_like: float, notes: str) -> str:
    """
    Saves a weather observation to the log for future reference.
    Automatically tracks if an alert was sent during this execution.
    
    Args:
        temperature: Current temperature in Celsius.
        feels_like: Feels-like temperature in Celsius.
        notes: Brief notes about the weather situation.
    
    Returns:
        Confirmation message.
    """
    global _alert_sent_in_this_run
    alert_sent = _alert_sent_in_this_run
    
    logger.info(f"[TOOL] save_weather_log - Temp: {temperature}°C, Alert: {alert_sent}")
    log_entry = {
        "timestamp": datetime.now().isoformat(),
        "temperature": temperature,
        "feels_like": feels_like,
        "alert_sent": alert_sent,
        "notes": notes
    }
    
    with open(LOG_FILE, "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    
    logger.info(f"[TOOL] save_weather_log - Saved to {LOG_FILE}")
    return f"Logged: {temperature}°C, alert_sent={alert_sent}"


@tool
def analyze_temperature_trend() -> dict:
    """
    Analyzes temperature trends from recent logs to detect patterns.
    Helps predict if cold weather is arriving or departing.
    
    Returns:
        Dictionary with: trend (rising/falling/stable), rate_per_day, data_points, oldest_temp, newest_temp, prediction
    """
    logger.info("[TOOL] analyze_temperature_trend - Analyzing recent temperature data...")
    try:
        with open(LOG_FILE, "r") as f:
            lines = f.readlines()
        
        if len(lines) < 2:
            logger.info("[TOOL] analyze_temperature_trend - Insufficient data for trend analysis")
            return {
                "trend": "unknown",
                "rate_per_day": 0.0,
                "data_points": len(lines),
                "prediction": "Need more historical data (minimum 2 data points)"
            }
        
        # Parse recent temperatures with timestamps
        temperatures = []
        for line in reversed(lines[-20:]):  # Last 20 entries
            try:
                entry = json.loads(line.strip())
                timestamp = datetime.fromisoformat(entry["timestamp"])
                temp = entry["temperature"]
                temperatures.append({"time": timestamp, "temp": temp})
            except (json.JSONDecodeError, KeyError):
                continue
        
        if len(temperatures) < 2:
            return {
                "trend": "unknown",
                "rate_per_day": 0.0,
                "data_points": len(temperatures),
                "prediction": "Insufficient valid data"
            }
        
        # Calculate trend
        oldest = temperatures[0]
        newest = temperatures[-1]
        time_diff_hours = (newest["time"] - oldest["time"]).total_seconds() / 3600
        temp_diff = newest["temp"] - oldest["temp"]
        
        # Convert to rate per day
        if time_diff_hours > 0:
            rate_per_day = (temp_diff / time_diff_hours) * 24
        else:
            rate_per_day = 0.0
        
        # Determine trend
        if abs(rate_per_day) < 0.5:
            trend = "stable"
            prediction = "Temperature relatively stable"
        elif rate_per_day > 0:
            trend = "rising"
            prediction = f"Warming trend: +{rate_per_day:.1f}°C/day - Cold spell ending"
        else:
            trend = "falling"
            prediction = f"Cooling trend: {rate_per_day:.1f}°C/day - Getting colder"
            
            # Predict when threshold will be crossed
            if newest["temp"] > COLD_ALERT_THRESHOLD:
                hours_to_threshold = (newest["temp"] - COLD_ALERT_THRESHOLD) / (-rate_per_day / 24)
                if 0 < hours_to_threshold < 72:  # Within next 3 days
                    prediction += f" - Will reach {COLD_ALERT_THRESHOLD}°C threshold in ~{hours_to_threshold:.0f} hours"
        
        result = {
            "trend": trend,
            "rate_per_day": round(rate_per_day, 2),
            "data_points": len(temperatures),
            "oldest_temp": round(oldest["temp"], 1),
            "newest_temp": round(newest["temp"], 1),
            "time_span_hours": round(time_diff_hours, 1),
            "prediction": prediction
        }
        
        logger.info(f"[TOOL] analyze_temperature_trend - Result: {trend}, {rate_per_day:.2f}°C/day")
        return result
        
    except FileNotFoundError:
        logger.info("[TOOL] analyze_temperature_trend - No log file found")
        return {
            "trend": "unknown",
            "rate_per_day": 0.0,
            "data_points": 0,
            "prediction": "No historical data available"
        }


@tool
def calculate_severity_level(temperature: float, feels_like: float, wind_speed: float, forecast_min: float) -> dict:
    """
    Calculates cold weather severity level based on multiple factors.
    More nuanced than simple threshold check.
    
    Args:
        temperature: Current temperature in Celsius
        feels_like: Feels-like temperature in Celsius
        wind_speed: Wind speed in m/s
        forecast_min: Minimum forecasted temperature in next 5 days
    
    Returns:
        Dictionary with: level (NORMAL/WATCH/WARNING/ALERT/EMERGENCY), score (0-100), factors, recommendation
    """
    logger.info(f"[TOOL] calculate_severity_level - Assessing: temp={temperature}°C, feels={feels_like}°C, wind={wind_speed}m/s")
    
    score = 0
    factors = []
    
    # Factor 1: Temperature severity (40 points max)
    if temperature < COLD_ALERT_THRESHOLD:
        temp_below = COLD_ALERT_THRESHOLD - temperature
        temp_score = min(40, temp_below * 4)  # Each degree below adds 4 points
        score += temp_score
        factors.append(f"Temperature {temp_below:.1f}°C below threshold (+{temp_score:.0f} points)")
    elif temperature < COLD_ALERT_THRESHOLD + 3:
        temp_score = 10
        score += temp_score
        factors.append(f"Approaching threshold (+{temp_score} points)")
    
    # Factor 2: Wind chill effect (30 points max)
    wind_chill_diff = abs(feels_like - temperature)
    if wind_chill_diff > 5:
        wind_score = min(30, wind_chill_diff * 3)
        score += wind_score
        factors.append(f"Significant wind chill: {wind_chill_diff:.1f}°C difference (+{wind_score:.0f} points)")
    
    # Factor 3: Forecast severity (20 points max)
    if forecast_min < COLD_ALERT_THRESHOLD:
        forecast_below = COLD_ALERT_THRESHOLD - forecast_min
        forecast_score = min(20, forecast_below * 2)
        score += forecast_score
        factors.append(f"Cold forecast ahead: {forecast_min:.1f}°C expected (+{forecast_score:.0f} points)")
    
    # Factor 4: Extreme conditions (10 points max)
    if temperature < -20:
        extreme_score = 10
        score += extreme_score
        factors.append(f"Extreme cold (<-20°C) (+{extreme_score} points)")
    
    # Determine level
    if score >= 70:
        level = "EMERGENCY"
        recommendation = "⛔ CRITICAL: Extreme danger. Avoid all outdoor activity. Check heating systems immediately."
    elif score >= 50:
        level = "ALERT"
        recommendation = "🚨 SEVERE: Dangerous conditions. Limit outdoor time. Dress in multiple layers."
    elif score >= 30:
        level = "WARNING"
        recommendation = "⚠️ CAUTION: Cold conditions. Take precautions if going outside."
    elif score >= 15:
        level = "WATCH"
        recommendation = "👀 MONITOR: Approaching cold threshold. Be prepared."
    else:
        level = "NORMAL"
        recommendation = "✅ Safe conditions. Normal precautions."
    
    result = {
        "level": level,
        "score": round(score, 1),
        "factors": factors,
        "recommendation": recommendation
    }
    
    logger.info(f"[TOOL] calculate_severity_level - Result: {level} (score: {score:.1f})")
    return result


@tool
def send_alert_email(subject: str, body: str) -> str:
    """
    Sends an email alert. Use only when conditions warrant an alert.
    Supports Unicode text with proper UTF-8 encoding.
    
    Args:
        subject: Email subject line (can include international characters and emojis).
        body: Email body with weather details and recommendations (can be multi-line with formatting).
    
    Returns:
        Confirmation message.
    """
    global _alert_sent_in_this_run
    
    logger.warning(f"[TOOL] send_alert_email - SENDING ALERT: {subject}")
    logger.info(f"[TOOL] send_alert_email - To: {RECIPIENT_EMAIL}")
    
    msg = MIMEText(body, 'plain', 'utf-8')  # Explicit UTF-8 for international characters
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = RECIPIENT_EMAIL
    
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.send_message(msg)
        _alert_sent_in_this_run = True  # Mark that alert was successfully sent
        logger.info(f"[TOOL] send_alert_email - Email sent successfully to {RECIPIENT_EMAIL}")
        return f"Alert email sent to {RECIPIENT_EMAIL}"
    except Exception as e:
        logger.error(f"[TOOL] send_alert_email - Failed to send email: {str(e)}")
        return f"Failed to send email: {str(e)}"


# --- AGENT ---

# Model selection:
# - Gemini 2.0 Flash: Best reasoning, 10-30s execution time
# - Ollama Qwen2.5:14b: 50-70% faster (5-10s), good reasoning, local
# - Ollama llama3.2: Very fast but simpler reasoning
logger.info("Initializing LiteLLM model: ollama/qwen2.5:14b")
# model = LiteLLMModel(model_id="gemini/gemini-2.0-flash")  # Cloud API (slower)
model = LiteLLMModel(model_id="ollama/qwen2.5:14b")  # Local model (faster)
# Alternative lightweight option:
# model = LiteLLMModel(model_id="ollama/llama3.2:3b")

logger.info("Creating CodeAgent with 11 tools (including intelligence features)")
agent = CodeAgent(
    tools=[
        get_current_weather,
        get_forecast,
        calculate_wind_chill,
        get_weekday_english,
        format_alert_email,
        get_recent_logs,
        check_recent_alert,
        analyze_temperature_trend,
        calculate_severity_level,
        save_weather_log,
        send_alert_email
    ],
    model=model,
    max_steps=12  # Increased for trend analysis and reasoning
)

# --- RUN ---

logger.info("Starting agent execution...")
logger.info("Task: Weather alert specialist for Tampere, Finland")

# Start timing
start_time = time.time()
logger.info(f"⏱️  Execution started at {datetime.now().strftime('%H:%M:%S')}")

result = agent.run(f"""
You are an INTELLIGENT weather analyst with advanced reasoning capabilities.
Think step-by-step and explain your reasoning process.

═══════════════════════════════════════════════════════════════════════
MISSION: Analyze Tampere weather and send intelligent, context-aware alerts
═══════════════════════════════════════════════════════════════════════

Alert threshold: {COLD_ALERT_THRESHOLD}°C

IMPORTANT DATA STRUCTURE:
- current_weather has: temperature, feels_like, wind_speed_ms, humidity, description
- forecast is a list where each day has: date, weekday_en, min_temp, max_temp, min_feels_like, max_feels_like, max_wind
  (Note: use min_temp and min_feels_like, NOT 'temp' or 'feels_like')

INTELLIGENT DECISION PROCESS (follow this reasoning chain):

STEP 1: GATHER DATA
→ Get current weather and 5-day forecast for Tampere
→ Get wind chill if needed using calculate_wind_chill()

STEP 2: ANALYZE TRENDS (NEW!)
→ Use analyze_temperature_trend() to understand if it's getting colder or warmer
→ Key insight: Is cold weather arriving, here, or departing?
→ Consider: "falling" trend = early warning needed, "rising" trend = cold spell ending

STEP 3: ASSESS SEVERITY (NEW!)
→ Use calculate_severity_level(temperature, feels_like, wind_speed, forecast_min)
→ This gives you WATCH/WARNING/ALERT/EMERGENCY level
→ Don't just check threshold - understand HOW severe it is

STEP 4: CHECK ALERT HISTORY
→ Use check_recent_alert(12) to see if alert sent in last 12 hours
→ REASONING: If trend is "falling" and severity is "ALERT" but alert WAS sent recently:
  * Skip duplicate alert if conditions haven't worsened significantly
  * But DO send update if severity increased (e.g., WARNING → EMERGENCY)

STEP 5: INTELLIGENT DECISION
Make smart decision based on ALL factors:

DON'T ALERT IF:
- Severity is NORMAL or WATCH (not urgent yet)
- Alert sent recently AND conditions haven't worsened
- Trend is "rising" (warming up) even if still below threshold

DO ALERT IF:
- Severity is ALERT or EMERGENCY
- No recent alert (or conditions significantly worse than last alert)
- Trend is "falling" and approaching critical levels (proactive warning)
- Duration: Will be cold for extended period (emphasize this)

STEP 6: CRAFT INTELLIGENT MESSAGE
If alerting:
→ Use format_alert_email() with current_weather, forecast, {COLD_ALERT_THRESHOLD}
→ ENHANCE the message with:
  • Trend information: "Temperature dropping rapidly at -2°C/day"
  • Severity level: "ALERT level: Dangerous conditions"
  • Duration: "Cold spell expected to last 3 days"
  • Context: "Colder than yesterday by 5°C"
→ Send with send_alert_email(email['subject'], email['body'])

STEP 7: LOG EVERYTHING
→ Always save_weather_log(temperature, feels_like, detailed_notes)
→ Notes should include: severity level, trend, decision reasoning

ADVANCED REASONING EXAMPLES:

Example 1 - Proactive Alert:
"Current: -13°C (2° above threshold), Trend: falling -3°C/day
→ Will cross threshold tomorrow. Severity: WARNING. Send ADVANCE warning."

Example 2 - Skip Duplicate:
"Current: -17°C, Trend: stable, Alert sent 6h ago, Severity unchanged
→ Don't spam user. Log observation only."

Example 3 - Update Alert:
"Current: -22°C, Alert sent 8h ago at -16°C. Severity escalated: WARNING → EMERGENCY
→ Send update: conditions significantly worse."

Think carefully. Explain your reasoning. Be intelligent, not just reactive.
""")

# End timing
end_time = time.time()
elapsed_time = end_time - start_time

logger.info("Agent execution completed")
logger.info(f"⏱️  Execution ended at {datetime.now().strftime('%H:%M:%S')}")
logger.info(f"⏱️  Total execution time: {elapsed_time:.2f} seconds ({elapsed_time/60:.1f} minutes)")

# Performance analysis
if elapsed_time > 30:
    logger.warning(f"⚠️  SLOW EXECUTION: {elapsed_time:.2f}s - Consider optimizing (see PERFORMANCE_ANALYSIS.md)")
elif elapsed_time > 15:
    logger.info(f"⚡ Moderate speed: {elapsed_time:.2f}s - Acceptable for complex reasoning")
else:
    logger.info(f"🚀 Good speed: {elapsed_time:.2f}s")

logger.info("=" * 80)
logger.info("FINAL RESULT:")
logger.info(result)
logger.info("=" * 80)

print("\n" + "=" * 80)
print("FINAL RESULT:")
print("=" * 80)
print(result)
print("=" * 80)
print(f"\n⏱️  Total execution time: {elapsed_time:.2f} seconds")
if elapsed_time > 15:
    print(f"💡 See PERFORMANCE_ANALYSIS.md for optimization tips")