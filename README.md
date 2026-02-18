# Weather Agent - Intelligent Weather Monitoring System

Intelligent weather agent implementation using LLM-based reasoning for weather alerts.

## 🌡️ Features

- **Automatic weather monitoring**: Tracks Tampere weather through OpenWeatherMap API
- **Forecast analysis**: Checks 5-day forecast
- **Smart alerts**: Sends email alert when temperature drops below threshold
- **Duplicate prevention**: Checks that same alert isn't sent within 12 hours
- **Detailed reports**: Stylishly formatted emails with comprehensive weather information

## 🚀 Installation

### 1. Clone repository

```bash
git clone https://github.com/YOUR_USERNAME/smolagents-poccing.git
cd smolagents-poccing
```

### 2. Install dependencies

```bash
pip install smolagents litellm requests
```

### 3. Configure API keys

Create `.env` file or set environment variables:

```bash
export OPENWEATHER_API_KEY="your_api_key_here"
export GEMINI_API_KEY="your_gemini_key_here"
export GMAIL_ADDRESS="your_email@gmail.com"
export GMAIL_APP_PASSWORD="your_app_password"
export RECIPIENT_EMAIL="recipient@example.com"
export COLD_ALERT_THRESHOLD="-15"
```

**Note**: Never commit API keys to GitHub!

## 📦 Files

- **weather_agent_intelligent.py** - Main program (Ollama/Gemini support)
- **weather_agent_pro.py** - Simpler version without LLM
- **test_weather_agent.py** - Unit tests
- **check_ollama.py** - Ollama configuration check

## 🔧 Usage

### With Gemini model (default):

```bash
python weather_agent_intelligent.py
```

### With Ollama model (faster, local):

1. Install Ollama:

```bash
brew install ollama
```

2. Download model:

```bash
ollama pull qwen2.5:14b
```

3. Start Ollama:

```bash
ollama serve
```

4. Run agent:

```bash
python weather_agent_intelligent.py
```

See detailed instructions: [QUICKSTART_OLLAMA.md](QUICKSTART_OLLAMA.md)

## 🧪 Testing

```bash
python -m pytest test_weather_agent.py -v
```

## ⚡ Performance

| Model              | Time   | Benefits               |
| ------------------ | ------ | ---------------------- |
| Gemini 2.0 Flash   | 10-30s | Best reasoning, cloud  |
| Ollama Qwen2.5:14b | 5-10s  | Fast, local, free      |
| Ollama llama3.2:3b | 3-8s   | Very fast, lightweight |

See: [PERFORMANCE_ANALYSIS.md](PERFORMANCE_ANALYSIS.md)

## 📊 Architecture

```
Weather Agent (Intelligent)
├── Tools (11 Python functions)
│   ├── get_current_weather() - Fetch current weather
│   ├── get_forecast() - Fetch 5-day forecast
│   ├── calculate_wind_chill() - Calculate wind chill temperature
│   ├── get_weekday_english() - Convert date to weekday name
│   ├── format_alert_email() - Format detailed alert email
│   ├── get_recent_logs() - Retrieve weather log history
│   ├── check_recent_alert() - Check if alert sent recently
│   ├── analyze_temperature_trend() - 🧠 Analyze temperature trends (NEW)
│   ├── calculate_severity_level() - 🧠 Multi-factor severity assessment (NEW)
│   ├── save_weather_log() - Save weather observation
│   └── send_alert_email() - Send email via SMTP
├── LLM Agent (smolagents CodeAgent)
│   ├── 🧠 Advanced reasoning with trend analysis
│   ├── 🧠 Proactive alerts (not just reactive)
│   ├── 🧠 Severity-based decisions (WATCH/WARNING/ALERT/EMERGENCY)
│   ├── Decides tool usage intelligently
│   ├── Analyzes weather data with context
│   └── Creates detailed reports
└── APIs
    ├── OpenWeatherMap API
    └── Gmail SMTP
```

**Intelligence Features:**

- 📈 **Trend Analysis**: Detects if temperature is rising/falling/stable
- ⚠️ **Severity Levels**: NORMAL/WATCH/WARNING/ALERT/EMERGENCY (0-100 score)
- 🔮 **Proactive Alerts**: Warns before threshold is crossed
- 🧠 **Context-Aware**: Considers trend, duration, wind chill, not just temperature
- 🚫 **Smart Deduplication**: Avoids spam, only sends when conditions change significantly

## 🛡️ Security

- **API keys**: Use environment variables, don't hardcode
- **Gmail**: Use app-specific password, not main password
- **.gitignore**: Ensure secrets don't go to GitHub

## 📝 License

MIT License

## 🤝 Development

Project uses:

- [smolagents](https://github.com/huggingface/smolagents) - Agent framework
- [LiteLLM](https://github.com/BerriAI/litellm) - Unified LLM interface
- [OpenWeatherMap API](https://openweathermap.org/api) - Weather data

## 📧 Contact

Questions and feedback welcome!
