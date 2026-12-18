import pytest

# One empty test per business rule. Fill them in as you implement the logic.
RULES = [
    "location is live only if under 30 seconds old",
    "never notify from a stale location",
    "one alert per student per trip",
    "one active trip per bus",
    "reject low-accuracy locations (over 50 m)",
    "reject future-dated locations",
    "eta is computed on the server",
    "students cannot read feedback; admins can",
]


@pytest.mark.parametrize("rule", RULES)
def test_rule(rule):
    pytest.skip(f"TODO: {rule}")
