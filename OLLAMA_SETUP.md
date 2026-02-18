# Ollama Qwen2.5:14b Setup Guide

## What is Ollama?

Ollama is a tool that lets you run large language models (LLMs) on your own computer. Benefits:

- **Speed**: No network latency (5-10s vs. 10-30s)
- **Privacy**: Data never leaves your machine
- **Free**: No API costs
- **Offline operation**: Works without internet

## Step 1: Install Ollama on macOS

### Option A: Homebrew (recommended)

```bash
brew install ollama
```

### Option B: Direct download

1. Go to: https://ollama.ai/download
2. Download macOS version
3. Install like a normal application

## Step 2: Start Ollama service

Ollama must be running in the background:

```bash
ollama serve
```

**Note**: Leave this terminal window open! Ollama runs in the background on port 11434.

### Verify Ollama is running:

Open a new terminal window:

```bash
curl http://localhost:11434
```

Should respond: `Ollama is running`

## Step 3: Download Qwen2.5:14b model

Qwen2.5:14b is an excellent model - good balance between speed and quality.

```bash
ollama pull qwen2.5:14b
```

**Download takes 5-15 minutes** (model is ~8GB).

### Alternative models:

If 14B is too heavy for your machine:

```bash
# Lighter, faster (2GB):
ollama pull llama3.2:3b

# Medium size (4GB):
ollama pull qwen2.5:7b

# Larger, better reasoning (16GB):
ollama pull qwen2.5:32b
```

## Step 4: Test the model

Try that the model works:

```bash
ollama run qwen2.5:14b
```

Type something, e.g.: "Hello, how are you?"

Exit: `Ctrl+D` or `/bye`

## Step 5: Modify weather_agent_intelligent.py

The code already has the necessary lines - comment out Gemini and enable Ollama:

```python
# Model selection:
# - Gemini 2.0 Flash: Best reasoning, 10-30s execution time
# - Ollama Qwen2.5:14b: 50-70% faster (5-10s), good reasoning, local
# - Ollama llama3.2: Very fast but simpler reasoning
logger.info("Initializing LiteLLM model: ollama/qwen2.5:14b")
# model = LiteLLMModel(model_id="gemini/gemini-2.0-flash")  # COMMENTED OUT
model = LiteLLMModel(model_id="ollama/qwen2.5:14b")  # ACTIVE
```

## Step 6: Run weather agent

```bash
python weather_agent_intelligent.py
```

**Expected execution time: 5-10 seconds** (vs. previous 15-30s)

---

## Common Issues

### "Connection refused" or "Cannot connect to Ollama"

**Solution**: Verify that Ollama service is running:

```bash
# Check if running:
ps aux | grep ollama

# If not, start it:
ollama serve
```

### "Model not found"

**Solution**: Download the model first:

```bash
ollama pull qwen2.5:14b
```

### Model is slow

**Reasons**:

- First run loads the model into memory (takes a moment)
- Subsequent runs are faster
- If your machine doesn't have much RAM (under 16GB), try a lighter model:

```bash
ollama pull qwen2.5:7b  # Smaller, faster
```

### Computer freezes

**Solution**: 14B model requires about 8-10GB RAM. If your machine has less than 16GB:

```bash
# Use a lighter model:
ollama pull llama3.2:3b
```

And change in code:

```python
model = LiteLLMModel(model_id="ollama/llama3.2:3b")
```

---

## Model Comparison

| Model              | Size | RAM need | Speed  | Reasoning  | Recommendation                |
| ------------------ | ---- | -------- | ------ | ---------- | ----------------------------- |
| llama3.2:3b        | 2GB  | 4GB      | ⚡⚡⚡ | ⭐⭐       | Fast, simple                  |
| qwen2.5:7b         | 4GB  | 6GB      | ⚡⚡   | ⭐⭐⭐     | Good balance                  |
| **qwen2.5:14b** ✅ | 8GB  | 10GB     | ⚡     | ⭐⭐⭐⭐   | **Recommended - best choice** |
| qwen2.5:32b        | 18GB | 24GB     | 🐌     | ⭐⭐⭐⭐⭐ | Only for powerful machines    |

---

## Automatic startup (optional)

If you want Ollama to start automatically:

### macOS (launchd)

```bash
# Ollama installs this automatically with Homebrew
# Check status:
brew services list | grep ollama

# Start automatically:
brew services start ollama
```

---

## Next Steps

1. ✅ Install Ollama
2. ✅ Start `ollama serve`
3. ✅ Download `ollama pull qwen2.5:14b`
4. ✅ Test `ollama run qwen2.5:14b`
5. ✅ Modify weather_agent_intelligent.py
6. ✅ Run `python weather_agent_intelligent.py`
7. 🎉 Enjoy 50-70% faster execution!

---

## More Information

- Ollama documentation: https://ollama.ai
- Model library: https://ollama.ai/library
- Qwen2.5 info: https://ollama.ai/library/qwen2.5
