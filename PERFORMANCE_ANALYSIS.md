# Weather Agent Performance Analysis

## Why is execution slow?

### Main bottlenecks:

### 1. **Multiple LLM API calls** ⚠️ BIGGEST IMPACT

Each agent step requires an API call to Gemini:

- **Step 1**: Model reads prompt, decides what to do → API call
- **Step 2**: Calls get_current_weather → Model analyzes result → API call
- **Step 3**: Calls get_forecast → Model analyzes result → API call
- **Step 4**: Calls get_recent_logs → Model analyzes result → API call
- **Step 5**: Decides whether to send email → API call
- **Step 6**: Calls save_weather_log → Model analyzes result → API call
- **Step 7**: Creates final_answer → API call

**Estimate**: 5-8 API calls × 1-3 seconds per call = **5-24 seconds**

### 2. **Long and complex prompt**

```
STEP 1 - Gather data:
- Get current weather (temperature, feels_like, wind, humidity)
- Get 5-day forecast
- Check recent logs for previous alerts

STEP 2 - Analyze conditions:
...
```

Problem:

- Long prompt (270 lines) → More tokens to process
- Complex logic → Model needs more "thinking time"
- Growing context history → Each step adds to history

**Estimate**: +20-30% processing time per step

### 3. **Context growth (Agent memory)**

After each tool call, context grows:

```
[System Prompt] +
[Task Description] +
[Tool 1 call + result] +
[Tool 2 call + result] +
[Tool 3 call + result] +
...
```

In the final step, model processes entire history → Slow

**Estimate**: Last steps 50-100% slower than first ones

### 4. **API latency (Network)**

- Gemini API is located on Google's servers
- Network delay: 50-200ms per request
- Not a major factor, but adds to total time

---

## Performance Comparison

| Usage                          | Estimated time | Why                                       |
| ------------------------------ | -------------- | ----------------------------------------- |
| **Gemini 2.0 Flash (current)** | 10-30s         | API latency + many steps                  |
| **Gemini 1.5 Flash**           | 8-25s          | Slightly faster, but less accurate        |
| **Ollama (llama3.2 local)**    | 3-15s          | No network delay, but weaker reasoning    |
| **GPT-4 Turbo**                | 15-40s         | Best reasoning, but slowest               |
| **Qwen 2.5:14B (Ollama)**      | 5-10s          | Good compromise between speed and quality |

---

## Optimization Strategies

### 🚀 Quick improvement (5-10s savings)

#### 1. Simpler prompt

```python
# Current (complex)
result = agent.run("""
Act as a weather alert specialist for Tampere, Finland.

STEP 1 - Gather data:
- Get current weather (temperature, feels_like, wind, humidity)
- Get 5-day forecast
- Check recent logs for previous alerts
...
""")

# Optimized (straightforward)
result = agent.run("""
Check Tampere weather and send alert if needed.

Tasks:
1. Get current weather and 5-day forecast
2. Check if any temperature < -15°C (default threshold)
3. Check logs - no alert in last 12 hours?
4. If both true: send email alert
5. Log the check

Be concise and efficient.
""")
```

**Savings**: 20-30% faster (2-6 seconds)

#### 2. Use `max_steps` parameter

```python
agent = CodeAgent(
    tools=[...],
    model=model,
    max_steps=8  # Limit number of steps
)
```

**Savings**: Prevents unnecessary iterations

#### 3. Local model (Ollama)

```python
# Switch from Gemini to Ollama
from smolagents import LiteLLMModel

model = LiteLLMModel(model_id="ollama/qwen2.5:14b")
# Or faster but weaker:
# model = LiteLLMModel(model_id="ollama/llama3.2:3b")
```

**Savings**: 50-70% faster (5-20 seconds)

---

### 🔧 Mid-level optimization (10-15s savings)

#### 4. Combine tools

Create one tool that does everything at once:

```python
@tool
def check_weather_and_decide() -> dict:
    """
    Fetches weather, checks conditions, decides on alert.
    Returns: {needs_alert: bool, data: {...}}
    """
    # Make all API calls at once
    current = get_current_weather()
    forecast = get_forecast()
    logs = get_recent_logs()

    # Decide immediately
    needs_alert = (
        current['temperature'] < -20 or
        any(day['min_temp'] < -20 for day in forecast)
    ) and not recent_alert_sent(logs)

    return {
        'needs_alert': needs_alert,
        'current': current,
        'forecast': forecast
    }
```

This reduces LLM calls:

- Before: 7-8 LLM calls
- After: 2-3 LLM calls

**Savings**: 60-70% faster (10-18 seconds)

#### 5. JSON Mode (if supported)

```python
model = LiteLLMModel(
    model_id="gemini/gemini-2.0-flash",
    response_format={"type": "json_object"}  # Structured output
)
```

**Savings**: 10-20% faster generation

---

### ⚡ Maximum optimization (15-25s savings)

#### 6. Fully code-based logic (no LLM for decision)

```python
def smart_weather_check():
    """
    Doesn't use LLM for logic - only for reporting
    """
    # 1. Fetch data (fast, direct API call)
    current = get_weather_api()
    forecast = get_forecast_api()

    # 2. Decision with pure code (instant)
    needs_alert = (
        current['temp'] < THRESHOLD or
        min(f['temp'] for f in forecast) < THRESHOLD
    )

    if needs_alert:
        send_email()

    # 3. Use LLM ONLY for report writing
    summary = model.generate(f"Summarize: {current}, {forecast}, alert={needs_alert}")
    return summary
```

**Savings**: 80-90% faster (25+ seconds) - But loses LLM reasoning capability

---

## Recommendation

**Best compromise between speed and intelligence:**

1. **Use Ollama Qwen2.5:14b locally** (if you want speed)
2. **Simplify prompt** (essential)
3. **Keep LLM reasoning** (important for intelligent decision making)

Example:

```python
model = LiteLLMModel(model_id="ollama/qwen2.5:14b")

result = agent.run("""
Check Tampere weather. Send email if temp < -15°C (default threshold) and no recent alert.
1. Get weather + forecast
2. Check logs
3. Decide and act
4. Log result
""")
```

**Expected time**: 5-10 seconds (vs. current 15-30s)

---

## Measurement Tool

Add timing measurements:

```python
import time

class TimedAgent:
    def __init__(self, agent):
        self.agent = agent
        self.timings = []

    def run(self, task):
        start = time.time()
        result = self.agent.run(task)
        elapsed = time.time() - start

        print(f"\n⏱️  Total time: {elapsed:.2f}s")
        return result

# Usage:
timed_agent = TimedAgent(agent)
result = timed_agent.run("...")
```
