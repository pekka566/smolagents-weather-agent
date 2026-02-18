# Performance Quick Reference

## TL;DR - Why slow and how to fix?

### 🐌 Problem

Program takes **15-30 seconds** because:

1. **5-8 API calls to Gemini** (each step takes 1-3s)
2. **Long complex prompt** (270 lines)
3. **Context grows** with each step

### ⚡ Quick solution (5-10s savings)

Simplify the prompt:

```python
# Change this:
result = agent.run("""
Act as a weather alert specialist for Tampere, Finland.

STEP 1 - Gather data:
- Get current weather (temperature, feels_like, wind, humidity)
- Get 5-day forecast
- Check recent logs for previous alerts
...
""")

# -> To this:
result = agent.run("""
Check Tampere weather and alert if temp < -15°C (default threshold).
1. Get weather + forecast
2. Check logs (no alert in 12h?)
3. If needed: send email
4. Log result
""")
```

### 🚀 Best solution (80% faster)

Use local Ollama model:

```python
# Change:
model = LiteLLMModel(model_id="gemini/gemini-2.0-flash")

# -> To this:
model = LiteLLMModel(model_id="ollama/qwen2.5:14b")
```

**Expected time**: 5-10 seconds (vs. 15-30s)

---

## Measure result

When you run the program, you'll see:

```
⏱️  Total execution time: 18.45 seconds
💡 See PERFORMANCE_ANALYSIS.md for optimization tips
```

---

## What takes time? (breakdown)

| Operation               | Time               | % of total time |
| ----------------------- | ------------------ | --------------- |
| API call to Gemini      | 1-3s × 5-8 times   | **70-80%**      |
| API call to OpenWeather | 0.2-0.5s × 2 times | 5-10%           |
| Email sending           | 0.5-1s             | 5-10%           |
| Other operations        | < 0.5s             | < 5%            |

**Solution**: Reduce LLM API calls or use faster model

---

## Model comparison (slowest to fastest)

```
GPT-4 Turbo:         15-40s  ⭐⭐⭐⭐⭐ (best quality)
Gemini 2.0 Flash:    10-30s  ⭐⭐⭐⭐☆ (good, current)
Gemini 1.5 Flash:     8-25s  ⭐⭐⭐☆☆ (faster, weaker)
Ollama Qwen2.5:14b    5-10s  ⭐⭐⭐⭐☆ (RECOMMENDED!)
Ollama Llama3.2:3b    3-8s   ⭐⭐☆☆☆ (fast, unreliable)
```

---

## Test speed

```bash
# Add timing:
time python weather_agent_intelligent.py

# Check logs:
cat weather_agent.log | grep "TIMING"
```

---

## More Info

See detailed analysis: [PERFORMANCE_ANALYSIS.md](PERFORMANCE_ANALYSIS.md)
