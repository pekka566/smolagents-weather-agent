from smolagents import CodeAgent, LiteLLMModel, DuckDuckGoSearchTool

if __name__ == "__main__":
    model = LiteLLMModel(model_id="ollama/qwen2.5:14b")
    agent = CodeAgent(
        tools=[DuckDuckGoSearchTool()],
        model=model,
    )

    # Now the agent can search the web!
    result = agent.run("What is the current weather in Paris?")
    print(result)