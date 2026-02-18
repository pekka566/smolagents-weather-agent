from smolagents import CodeAgent, LiteLLMModel

if __name__ == "__main__":
    # Initialize a model using Ollama
    model = LiteLLMModel(model_id="ollama/qwen2.5:14b")

    # Create an agent with no tools
    agent = CodeAgent(tools=[], model=model)

    # Run the agent with a task
    result = agent.run("Calculate the sum of numbers from 1 to 10")
    print(result)