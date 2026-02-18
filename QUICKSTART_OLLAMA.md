# Weather Agent - Ollama Quick Start

## 🚀 Quick Start (5 minutes)

### 1. Install Ollama

```bash
brew install ollama
```

### 2. Start Ollama

```bash
ollama serve
```

Leave this terminal window open!

### 3. Download model (in new terminal)

```bash
ollama pull qwen2.5:14b
```

Wait 5-15 min (model is ~8GB).

### 4. Verify everything works

```bash
python check_ollama.py
```

Should print: "🎉 All checks passed!"

### 5. Run weather agent

```bash
python weather_agent_intelligent.py
```

**Result**: ⚡ 5-10 seconds (vs. previous 15-30s)

---

## 📚 Detailed Instructions

See: [OLLAMA_SETUP.md](OLLAMA_SETUP.md)

---

## ❓ Issues?

### Cannot connect to Ollama

```bash
# Verify Ollama is running:
ollama serve
```

### Model not found

```bash
# Download model:
ollama pull qwen2.5:14b
```

### Too slow / computer freezes

```bash
# Use lighter model (2GB):
ollama pull llama3.2:3b
```

And change in [weather_agent_intelligent.py](weather_agent_intelligent.py#L224):

```python
model = LiteLLMModel(model_id="ollama/llama3.2:3b")
```

---

## 🔄 Return to Gemini model

If you want to return to Gemini model, change [weather_agent_intelligent.py](weather_agent_intelligent.py#L222-L224):

```python
logger.info("Initializing LiteLLM model: gemini/gemini-2.0-flash")
model = LiteLLMModel(model_id="gemini/gemini-2.0-flash")
# model = LiteLLMModel(model_id="ollama/qwen2.5:14b")
```

---

## 📊 Performance Comparison

| Model                     | Time   | Benefits               |
| ------------------------- | ------ | ---------------------- |
| **Ollama Qwen2.5:14b** ✅ | 5-10s  | Fast, local, free      |
| Gemini 2.0 Flash          | 10-30s | Best reasoning, cloud  |
| Ollama llama3.2:3b        | 3-8s   | Very fast, lightweight |
