import pytest
from app import (
    calculate_transport_footprint,
    calculate_energy_footprint,
    calculate_diet_footprint,
    validate_user_context,
    repository,
    FootprintRecord,
    Analytics,
    DecisionEngine,
)

def test_pure_calculations():
    """Verify primary calculation coefficients and formulas for transport, energy, and diet."""
    # Transport (petrol car factor is 0.21, ev factor is 0.03)
    assert calculate_transport_footprint(100.0, "petrol car") == 21.0
    assert calculate_transport_footprint(100.0, "ev") == 3.0
    
    # Energy (high efficiency: 0.5 * 0.8 = 0.4; low efficiency: 0.5 * 1.2 = 0.6)
    assert calculate_energy_footprint(100.0, "high efficiency") == 40.0
    assert calculate_energy_footprint(100.0, "low efficiency") == 60.0
    
    # Diet (vegan factor 0.5, vegetarian 1.5, meat-heavy 3.0)
    assert calculate_diet_footprint(10, "vegan") == 5.0
    assert calculate_diet_footprint(10, "vegetarian") == 15.0

def test_validation_ranges():
    """Verify input normalization and range limit validation logic."""
    # Valid execution
    context = validate_user_context(
        "user_123", "2026-06", 100.0, "ev", 150.0, "high efficiency", 30, "vegan"
    )
    assert context.user_id == "user_123"
    
    # Alphanumeric validator rejection
    with pytest.raises(ValueError):
        validate_user_context(
            "user!@#", "2026-06", 100.0, "ev", 150.0, "high efficiency", 30, "vegan"
        )
        
    # Limit validator rejection
    with pytest.raises(ValueError):
        validate_user_context(
            "user_123", "2026-06", 50000.0, "ev", 150.0, "high efficiency", 30, "vegan"
        )

def test_repository_logic():
    """Verify database memory indexing, persistent writes, averages, and trend evaluations."""
    # First record persistence
    rec1 = FootprintRecord("user_x", "2026-04", 10.0, 20.0, 30.0, 60.0)
    repository.add(rec1)
    
    assert repository.get_last_record("user_x").total == 60.0
    assert repository.get_previous_record("user_x") is None
    assert repository.get_baseline_total("user_x") == 60.0
    
    # Second record persistence
    rec2 = FootprintRecord("user_x", "2026-05", 20.0, 30.0, 30.0, 80.0)
    repository.add(rec2)
    
    assert repository.get_last_record("user_x").total == 80.0
    assert repository.get_previous_record("user_x").total == 60.0
    assert repository.get_baseline_total("user_x") == 70.0  # Average: (60 + 80) / 2
    
    # Running average window check
    assert repository.get_running_average("user_x", window=2) == 70.0
    
    # Trend evaluation check
    assert repository.get_trend("user_x") in {"Stable", "Improving", "Worsening"}

def test_analytics_and_decision_engine():
    """Verify dynamic report generation, priority recommendations, and monthly metrics."""
    context = validate_user_context(
        "user_test", "2026-06", 200.0, "petrol car", 300.0, "low efficiency", 30, "meat-heavy"
    )
    
    # Analytics engine check
    analytics = Analytics(context, repository)
    assert analytics.total > 0.0
    assert len(analytics.report.breakdown) == 3
    assert analytics.report.risk.label in {"Low", "Moderate", "High"}
    
    # Decision engine checks
    decision = DecisionEngine(analytics)
    assert decision.recommendation.highest_category in {"Transport", "Energy", "Diet"}
    assert len(decision.recommendation.priority_actions) > 0
    assert decision.monthly_summary.overall_assessment != ""

def test_cli_main():
    """Verify CLI introduction, validation prompts, print rendering, and simulations."""
    from unittest.mock import patch
    import app
    
    input_sequence = [
        "invalid_user_id!!",   # Fails regex validator (prompt_text retry)
        "test_cli_user",       # Succeeds
        "2026-06",             # month_label
        "invalid_distance",    # Fails float numeric parse (parse_strict_numeric retry)
        "150.0",               # Succeeds
        "99",                  # Choices index out of bounds (prompt_choice retry)
        "ev",                  # Succeeds
        "200.0",               # electricity
        "high efficiency",     # efficiency
        "30",                  # diet days
        "vegan",               # diet profile
        "yes",                 # Run what-if analysis
        "no"                   # Do not run another simulation loop - exits
    ]
    
    input_iterator = iter(input_sequence)
    
    with patch("builtins.input", lambda *args: next(input_iterator)):
        app.main()

