#!/usr/bin/env python3
"""
Quick check script to verify Ollama is running and has the required model.
Run this before running weather_agent_intelligent.py with Ollama.
"""

import requests
import sys

def check_ollama_running():
    """Check if Ollama service is running."""
    print("🔍 Checking if Ollama is running...")
    try:
        response = requests.get("http://localhost:11434", timeout=2)
        if response.status_code == 200:
            print("✅ Ollama is running!")
            return True
        else:
            print(f"❌ Ollama responded with status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to Ollama")
        print("   Start it with: ollama serve")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def check_model_exists(model_name="qwen2.5:14b"):
    """Check if the required model is downloaded."""
    print(f"\n🔍 Checking if model '{model_name}' is available...")
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get("models", [])
            model_names = [m["name"] for m in models]
            
            if any(model_name in name for name in model_names):
                print(f"✅ Model '{model_name}' is available!")
                return True
            else:
                print(f"❌ Model '{model_name}' not found")
                print(f"   Available models: {', '.join(model_names) if model_names else 'None'}")
                print(f"\n   Download it with: ollama pull {model_name}")
                return False
        else:
            print(f"❌ Failed to get model list (status {response.status_code})")
            return False
    except Exception as e:
        print(f"❌ Error checking models: {e}")
        return False

def test_model_inference(model_name="qwen2.5:14b"):
    """Test if the model can generate a response."""
    print(f"\n🔍 Testing model '{model_name}' inference...")
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": model_name,
                "prompt": "Say 'Hello' in one word.",
                "stream": False
            },
            timeout=30
        )
        if response.status_code == 200:
            result = response.json()
            response_text = result.get("response", "").strip()
            print(f"✅ Model responded: '{response_text}'")
            return True
        else:
            print(f"❌ Model inference failed (status {response.status_code})")
            return False
    except requests.exceptions.Timeout:
        print("❌ Model inference timed out (model might be loading...)")
        print("   Try again in a few seconds")
        return False
    except Exception as e:
        print(f"❌ Error during inference: {e}")
        return False

def main():
    print("=" * 60)
    print("Ollama Configuration Check")
    print("=" * 60)
    
    # Check 1: Is Ollama running?
    if not check_ollama_running():
        print("\n📋 To fix:")
        print("   1. Install Ollama: brew install ollama")
        print("   2. Start service: ollama serve")
        sys.exit(1)
    
    # Check 2: Is the model downloaded?
    model_name = "qwen2.5:14b"
    if not check_model_exists(model_name):
        print("\n📋 To fix:")
        print(f"   ollama pull {model_name}")
        print("\n💡 Alternative lightweight models:")
        print("   ollama pull llama3.2:3b  # 2GB, very fast")
        print("   ollama pull qwen2.5:7b   # 4GB, balanced")
        sys.exit(1)
    
    # Check 3: Can the model respond?
    if not test_model_inference(model_name):
        print("\n📋 Model might be loading...")
        print("   Wait a few seconds and try again")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("🎉 All checks passed! You can now run:")
    print("   python weather_agent_intelligent.py")
    print("=" * 60)

if __name__ == "__main__":
    main()
