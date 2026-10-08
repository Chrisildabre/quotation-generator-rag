TIER_1_MODEL = "openai/gpt-oss-20b"   # fast/cheap default tier
TIER_2_MODEL = "openai/gpt-oss-120b"  # escalation tier for low-confidence re-extraction

# Simulated OpenAI gpt-4o-mini pricing (published rates, as of training data) —
# used ONLY to estimate what this would have cost on a paid API, for comparison.
# No real OpenAI calls are made; this is a cost-avoidance demonstration, not real billing.
SIMULATED_INPUT_COST_PER_1K = 0.00015
SIMULATED_OUTPUT_COST_PER_1K = 0.0006


def simulate_openai_cost(prompt_tokens: int, completion_tokens: int) -> float:
    return round(
        (prompt_tokens / 1000) * SIMULATED_INPUT_COST_PER_1K
        + (completion_tokens / 1000) * SIMULATED_OUTPUT_COST_PER_1K,
        6,
    )