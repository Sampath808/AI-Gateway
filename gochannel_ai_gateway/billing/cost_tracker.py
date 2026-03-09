# Simple hardcoded pricing table, but can be loaded from DB
MODEL_PRICING = {
    "openai/gpt-4o": {
        "input": 0.005,
        "output": 0.015
    },
    "anthropic/claude-3-sonnet": {
        "input": 0.003,
        "output": 0.015
    },
    "gemini/gemini-pro": {
        "input": 0.0005,
        "output": 0.0015
    }
}

def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    price = MODEL_PRICING.get(model)
    if not price:
        return 0.0

    input_cost = (prompt_tokens / 1000) * price["input"]
    output_cost = (completion_tokens / 1000) * price["output"]

    return round(input_cost + output_cost, 6)
