from smolagents import CodeAgent, LiteLLMModel, tool
import requests
import smtplib
from email.mime.text import MIMEText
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
    response.raise_for_status()  # Check HTTP errors
    data = response.json()
    
    # Check that API returned correct data
    if "main" not in data or "temp" not in data["main"]:
        raise ValueError(f"API response doesn't contain temperature data: {data}")
    
    return data["main"]["temp"]


@tool
def send_cold_alert_email(temperature: float) -> str:
    """
    Sends email alert about cold weather.
    
    Args:
        temperature: Current temperature in Celsius.
    
    Returns:
        Confirmation message.
    """
    subject = "🥶 Cold Weather Alert Tampere!"
    body = f"""
    Alert: It's very cold in Tampere!
    
    Temperature: {temperature}°C
    
    Dress warmly!
    """
    
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = RECIPIENT_EMAIL
    
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.send_message(msg)
    
    return f"Email sent to {RECIPIENT_EMAIL}"


# --- AGENT ---

if __name__ == "__main__":
    model = LiteLLMModel(model_id="ollama/qwen2.5:14b")

    agent = CodeAgent(
        tools=[get_tampere_temperature, send_cold_alert_email],
        model=model
    )

    # Run agent
    result = agent.run("""
    Check Tampere temperature.
    If temperature is below -8 degrees, send email alert.
    If temperature is above -8 degrees, just report the current temperature.
    """)

    print(result)