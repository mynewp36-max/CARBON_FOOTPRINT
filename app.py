"""Advanced Carbon Footprint Tracker & Assistant for eco-conscious urban professionals.

This module provides a production-ready CLI application that is modular,
secure, efficient, and easy to test. It preserves pure calculation functions,
isolates validation, repository, analytics, reporting, rendering, and CLI orchestration.
"""
from __future__ import annotations

from functools import lru_cache
import json
import logging
import os
import re
from dataclasses import asdict, dataclass, field
from types import MappingProxyType
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Configuration & Constants
# ---------------------------------------------------------------------------
logger = logging.getLogger("carbon_footprint_tracker")
handler = logging.StreamHandler()
handler.setFormatter(
    logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
)
logger.addHandler(handler)
logger.setLevel(logging.INFO)

BASE_ELECTRICITY_COEFFICIENT_KG_PER_KWH: float = 0.5

TRANSPORT_EMISSION_FACTORS: Mapping[str, float] = MappingProxyType(
    {
        "petrol car": 0.21,
        "public transport": 0.05,
        "ev": 0.03,
    }
)

DIET_EMISSION_FACTORS: Mapping[str, float] = MappingProxyType(
    {
        "meat-heavy": 3.0,
        "vegetarian": 1.5,
        "vegan": 0.5,
    }
)

ENERGY_EFFICIENCY_MODIFIERS: Mapping[str, float] = MappingProxyType(
    {
        "high efficiency": 0.8,
        "low efficiency": 1.2,
    }
)

ENERGY_COEFFICIENTS: Mapping[str, float] = MappingProxyType(
    {tier: BASE_ELECTRICITY_COEFFICIENT_KG_PER_KWH * modifier for tier, modifier in ENERGY_EFFICIENCY_MODIFIERS.items()}
)

MAX_DISTANCE_KM: float = 10000.0
MAX_KWH: float = 100000.0
MIN_DIET_DAYS: int = 1
MAX_DIET_DAYS: int = 31
MAX_USER_ID_LENGTH: int = 32
MAX_MONTH_LABEL_LENGTH: int = 32

VALID_TRANSPORT_CHOICES: Tuple[str, ...] = tuple(TRANSPORT_EMISSION_FACTORS.keys())
VALID_DIET_CHOICES: Tuple[str, ...] = tuple(DIET_EMISSION_FACTORS.keys())
VALID_ENERGY_CHOICES: Tuple[str, ...] = tuple(ENERGY_COEFFICIENTS.keys())

NUMERIC_FLOAT_PATTERN = re.compile(r"^\d+(?:\.\d+)?$")
NUMERIC_INT_PATTERN = re.compile(r"^\d+$")
USER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
MONTH_LABEL_PATTERN = re.compile(r"^[A-Za-z0-9 _-]{1,32}$")

RISK_LEVELS: Tuple[Tuple[str, float], ...] = (
    ("Very Low", 50.0),
    ("Low", 100.0),
    ("Moderate", 200.0),
    ("High", 350.0),
    ("Very High", float("inf")),
)

CONFIG: Dict[str, object] = {
    "emission_factors": {
        "transport": TRANSPORT_EMISSION_FACTORS,
        "diet": DIET_EMISSION_FACTORS,
        "energy_coeffs": ENERGY_COEFFICIENTS,
    },
    "limits": {
        "max_distance_km": MAX_DISTANCE_KM,
        "max_kwh": MAX_KWH,
        "min_diet_days": MIN_DIET_DAYS,
        "max_diet_days": MAX_DIET_DAYS,
    },
    "risk_levels": RISK_LEVELS,
    "prompts": {
        "user_id": "Enter your stable user ID",
        "month_label": "Enter the month label (e.g., 2026-06)",
        "distance": "Monthly transport distance in kilometers",
        "transport_mode": "Primary transport mode",
        "electricity": "Monthly electricity consumption in kWh",
        "efficiency": "Appliance efficiency tier",
        "diet_days": "Number of diet-tracking days",
        "diet_type": "Primary diet type",
    },
    "headers": {
        "breakdown": ("Category", "Emission (kg)", "Share"),
        "improvement": ("Category", "Current", "Potential Total", "Reduction", "Reduction %"),
        "what_if": ("Category", "Alternative", "New Total", "Savings", "Pct"),
    },
}

# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class UserContext:
    user_id: str
    month_label: str
    distance_km: float
    transport_mode: str
    electricity_kwh: float
    efficiency_tier: str
    diet_days: int
    diet_type: str


@dataclass(frozen=True)
class FootprintRecord:
    user_id: str
    month_label: str
    transport: float
    energy: float
    diet: float
    total: float


@dataclass(frozen=True)
class CategoryBreakdown:
    category: str
    kg: float
    pct: float


@dataclass(frozen=True)
class RiskAssessment:
    label: str
    explanation: str


@dataclass(frozen=True)
class ImprovementOpportunity:
    category: str
    current: float
    potential_total: float
    reduction_kg: float
    reduction_pct: float


@dataclass(frozen=True)
class PriorityAction:
    category: str
    reason: str
    expected: str
    reduction_kg: float
    reduction_pct: float
    priority: int


@dataclass(frozen=True)
class WhatIfScenario:
    category: str
    alternative: str
    new_total: float
    savings: float
    percent: float


@dataclass(frozen=True)
class ComparisonPoint:
    reference: str
    value: float
    delta_pct: float


@dataclass(frozen=True)
class RecommendationReport:
    overall_assessment: str
    highest_category: str
    highest_value_kg: float
    practical_strategy: str
    estimated_improvement_kg: float
    estimated_improvement_pct: float
    priority_actions: Tuple[str, ...]


@dataclass(frozen=True)
class MonthlySummary:
    overall_assessment: str
    major_emission_source: str
    biggest_opportunity: str
    positive_observations: Tuple[str, ...]
    recommended_next_focus: str
    prioritized_actions: Tuple[PriorityAction, ...]


@dataclass(frozen=True)
class AnalyticsReport:
    transport: float
    energy: float
    diet: float
    total: float
    breakdown: Tuple[CategoryBreakdown, ...]
    risk: RiskAssessment
    improvements: Tuple[ImprovementOpportunity, ...]
    priority_order: Tuple[ImprovementOpportunity, ...]
    what_if_scenarios: Tuple[WhatIfScenario, ...]
    comparison_points: Tuple[ComparisonPoint, ...]
    progress_text: str
    trend: str


# ---------------------------------------------------------------------------
# Repository
# ---------------------------------------------------------------------------

class HistoricalRepository:
    def __init__(self, storage_path: str = "data/history.json") -> None:
        self._storage_path = storage_path
        self._records_by_user: Dict[str, List[FootprintRecord]] = {}
        self._summary_by_user: Dict[str, Dict[str, object]] = {}
        self._load_from_storage()

    def _ensure_storage_exists(self) -> None:
        os.makedirs(os.path.dirname(self._storage_path), exist_ok=True)
        if not os.path.exists(self._storage_path):
            with open(self._storage_path, "w") as f:
                json.dump([], f)

    def _load_from_storage(self) -> None:
        self._ensure_storage_exists()
        try:
            with open(self._storage_path, "r") as f:
                data = json.load(f)
                for item in data:
                    record = FootprintRecord(**item)
                    self._add_to_memory(record)
        except (json.JSONDecodeError, TypeError, KeyError) as e:
            logger.error("repository.load_error path=%s error=%s", self._storage_path, e)

    def _add_to_memory(self, record: FootprintRecord) -> None:
        records = self._records_by_user.setdefault(record.user_id, [])
        summary = self._summary_by_user.setdefault(record.user_id, {
            "count": 0,
            "sum": 0.0,
            "best": None,
            "worst": None,
            "previous": None,
            "last": None,
        })
        summary["previous"] = summary.get("last")
        summary["last"] = record
        summary["count"] = summary.get("count", 0) + 1
        summary["sum"] = float(summary.get("sum", 0.0)) + record.total
        best = summary.get("best")
        worst = summary.get("worst")
        if best is None or record.total < best.total:
            summary["best"] = record
        if worst is None or record.total > worst.total:
            summary["worst"] = record
        records.append(record)

    def _save_to_storage(self) -> None:
        all_records = [
            asdict(record)
            for user_records in self._records_by_user.values()
            for record in user_records
        ]
        with open(self._storage_path, "w") as f:
            json.dump(all_records, f, indent=2)

    def add(self, record: FootprintRecord) -> None:
        self._add_to_memory(record)
        self._save_to_storage()
        logger.info(
            "repository.update user_id=%s month_label=%s total=%.2f",
            record.user_id,
            record.month_label,
            record.total,
        )

    def get_history(self, user_id: str) -> List[FootprintRecord]:
        return list(self._records_by_user.get(user_id, []))

    def get_previous_record(self, user_id: str) -> Optional[FootprintRecord]:
        summary = self._summary_by_user.get(user_id)
        return summary.get("previous") if summary else None

    def get_last_record(self, user_id: str) -> Optional[FootprintRecord]:
        summary = self._summary_by_user.get(user_id)
        return summary.get("last") if summary else None

    def get_baseline_total(self, user_id: str) -> Optional[float]:
        summary = self._summary_by_user.get(user_id)
        if not summary:
            return None
        count = summary.get("count", 0)
        if count == 0:
            return None
        return float(summary.get("sum", 0.0)) / float(count)

    def get_best_record(self, user_id: str) -> Optional[FootprintRecord]:
        summary = self._summary_by_user.get(user_id)
        return summary.get("best") if summary else None

    def get_worst_record(self, user_id: str) -> Optional[FootprintRecord]:
        summary = self._summary_by_user.get(user_id)
        return summary.get("worst") if summary else None

    def get_running_average(self, user_id: str, window: int = 3) -> Optional[float]:
        history = self._records_by_user.get(user_id, [])
        if not history:
            return None
        window = max(1, min(window, len(history)))
        recent = history[-window:]
        return sum(record.total for record in recent) / len(recent)

    def get_trend(self, user_id: str) -> str:
        last = self.get_last_record(user_id)
        running = self.get_running_average(user_id, window=3)
        if last is None or running is None:
            return "Stable"
        diff = (running - last.total) / running if running != 0 else 0.0
        if diff > 0.02:
            return "Improving"
        if diff < -0.02:
            return "Worsening"
        return "Stable"


repository = HistoricalRepository()


# ---------------------------------------------------------------------------
# Validation Engine
# ---------------------------------------------------------------------------


@lru_cache(maxsize=128)
def normalize_choice(value: str) -> str:
    return value.strip().lower()


@lru_cache(maxsize=128)
def sanitize_numeric_string(raw_value: str) -> str:
    normalized = "".join(ch for ch in raw_value if not ch.isspace())
    if not normalized or not normalized.isascii() or len(normalized) > 24 or any(ord(ch) < 32 for ch in normalized):
        raise ValueError("Invalid numeric input format.")
    return normalized


@lru_cache(maxsize=128)
def validate_text_input(raw_value: str, pattern: re.Pattern[str], max_length: int) -> str:
    if not raw_value or len(raw_value) > max_length or not raw_value.isascii() or any(ord(ch) < 32 for ch in raw_value):
        raise ValueError("Invalid text input format.")
    if not pattern.fullmatch(raw_value):
        raise ValueError("Text input does not match expected pattern.")
    return raw_value


def validate_choice_value(raw_value: str, options: Sequence[str]) -> str:
    if not raw_value or len(raw_value) > 64 or any(ord(ch) < 32 for ch in raw_value):
        raise ValueError("Invalid choice input.")
    if raw_value.isdigit():
        index = int(raw_value) - 1
        if 0 <= index < len(options):
            return options[index]
    normalized = normalize_choice(raw_value)
    normalized_options = [normalize_choice(option) for option in options]
    if normalized in normalized_options:
        return options[normalized_options.index(normalized)]
    raise ValueError("Unsupported choice.")


def parse_strict_numeric(prompt_message: str, value_type: type, min_value: float, max_value: float):
    while True:
        raw_value = input(f"{prompt_message}: ").strip()
        try:
            sanitized = sanitize_numeric_string(raw_value)
            if value_type is int:
                if not NUMERIC_INT_PATTERN.fullmatch(sanitized):
                    raise ValueError("Integer input contains invalid characters.")
                parsed_value = int(sanitized)
            else:
                if not NUMERIC_FLOAT_PATTERN.fullmatch(sanitized):
                    raise ValueError("Floating-point input contains invalid characters.")
                parsed_value = float(sanitized)
            if parsed_value < min_value or parsed_value > max_value:
                raise ValueError(f"Value must be between {min_value} and {max_value}.")
            return parsed_value
        except ValueError as error:
            logger.warning(
                "validation.failure prompt=%s raw=%r error=%s",
                prompt_message,
                raw_value,
                error,
            )
            print(f"Invalid entry. Enter a numeric value between {min_value} and {max_value}.")


def prompt_text(prompt_message: str, pattern: re.Pattern[str]) -> str:
    while True:
        raw_value = input(f"{prompt_message}: ").strip()
        try:
            return validate_text_input(raw_value, pattern, 64)
        except ValueError as error:
            logger.warning(
                "validation.failure prompt=%s raw=%r error=%s",
                prompt_message,
                raw_value,
                error,
            )
            print("Invalid input. Please enter a stable alphanumeric identifier.")


def prompt_choice(prompt_message: str, options: Tuple[str, ...]) -> str:
    option_rows = tuple((str(index), option.title()) for index, option in enumerate(options, 1))
    while True:
        print_table(("Index", "Choice"), option_rows)
        raw_value = input(f"{prompt_message} (enter number or name): ").strip()
        try:
            return validate_choice_value(raw_value, options)
        except ValueError as error:
            logger.warning("validation.failure choice raw=%r error=%s", raw_value, error)
            print("Invalid choice. Select a valid option from the list.")


# ---------------------------------------------------------------------------
# Pure Calculation Functions
# ---------------------------------------------------------------------------


@lru_cache(maxsize=128)
def calculate_transport_footprint(distance: float, mode: str) -> float:
    factor = TRANSPORT_EMISSION_FACTORS[normalize_choice(mode)]
    return round(distance * factor, 2)


@lru_cache(maxsize=128)
def calculate_energy_footprint(kwh: float, efficiency_tier: str) -> float:
    coefficient = ENERGY_COEFFICIENTS[normalize_choice(efficiency_tier)]
    return round(kwh * coefficient, 2)


@lru_cache(maxsize=128)
def calculate_diet_footprint(days: int, diet_type: str) -> float:
    factor = DIET_EMISSION_FACTORS[normalize_choice(diet_type)]
    return round(days * factor, 2)


def calculate_totals(context: UserContext) -> Tuple[float, float, float, float]:
    transport = calculate_transport_footprint(context.distance_km, context.transport_mode)
    energy = calculate_energy_footprint(context.electricity_kwh, context.efficiency_tier)
    diet = calculate_diet_footprint(context.diet_days, context.diet_type)
    total = round(transport + energy + diet, 2)
    return transport, energy, diet, total


def percentage_delta(current: float, baseline: float) -> float:
    if baseline is None or baseline == 0.0:
        return 0.0
    return round(((current - baseline) / baseline) * 100, 2)


def classify_risk(total: float) -> RiskAssessment:
    for label, upper in RISK_LEVELS:
        if total <= upper:
            explanation = (
                f"Total monthly emissions {total:.2f} kg CO2 falls into '{label}' "
                f"(threshold <= {upper if upper != float('inf') else '∞'} kg)."
            )
            return RiskAssessment(label, explanation)
    return RiskAssessment("Unknown", "Unable to classify risk.")


def build_category_breakdown(transport: float, energy: float, diet: float, total: float) -> Tuple[CategoryBreakdown, ...]:
    if total <= 0:
        return (
            CategoryBreakdown("Transport", transport, 0.0),
            CategoryBreakdown("Energy", energy, 0.0),
            CategoryBreakdown("Diet", diet, 0.0),
        )
    return (
        CategoryBreakdown("Transport", transport, round((transport / total) * 100, 2)),
        CategoryBreakdown("Energy", energy, round((energy / total) * 100, 2)),
        CategoryBreakdown("Diet", diet, round((diet / total) * 100, 2)),
    )


def build_improvement_opportunities(context: UserContext, transport: float, energy: float, diet: float, total: float) -> Tuple[ImprovementOpportunity, ...]:
    best_transport = round(context.distance_km * min(TRANSPORT_EMISSION_FACTORS.values()), 2)
    transport_total = round(best_transport + energy + diet, 2)
    transport_reduction = round(total - transport_total, 2)

    best_energy = round(context.electricity_kwh * min(ENERGY_COEFFICIENTS.values()), 2)
    energy_total = round(transport + best_energy + diet, 2)
    energy_reduction = round(total - energy_total, 2)

    best_diet = round(context.diet_days * min(DIET_EMISSION_FACTORS.values()), 2)
    diet_total = round(transport + energy + best_diet, 2)
    diet_reduction = round(total - diet_total, 2)

    def relative_pct(reduction: float) -> float:
        return round((reduction / total) * 100, 2) if total != 0 else 0.0

    return (
        ImprovementOpportunity("Transport", transport, transport_total, max(0.0, transport_reduction), max(0.0, relative_pct(transport_reduction))),
        ImprovementOpportunity("Energy", energy, energy_total, max(0.0, energy_reduction), max(0.0, relative_pct(energy_reduction))),
        ImprovementOpportunity("Diet", diet, diet_total, max(0.0, diet_reduction), max(0.0, relative_pct(diet_reduction))),
    )


def build_what_if_scenarios(context: UserContext, transport: float, energy: float, diet: float, total: float) -> Tuple[WhatIfScenario, ...]:
    scenarios: List[WhatIfScenario] = []
    for alt_mode in VALID_TRANSPORT_CHOICES:
        if alt_mode == context.transport_mode:
            continue
        new_transport = calculate_transport_footprint(context.distance_km, alt_mode)
        new_total = round(new_transport + energy + diet, 2)
        savings = round(total - new_total, 2)
        percent = round((savings / total) * 100, 2) if total != 0 else 0.0
        scenarios.append(WhatIfScenario("Transport", alt_mode.title(), new_total, savings, percent))

    for alt_diet in VALID_DIET_CHOICES:
        if alt_diet == context.diet_type:
            continue
        new_diet = calculate_diet_footprint(context.diet_days, alt_diet)
        new_total = round(transport + energy + new_diet, 2)
        savings = round(total - new_total, 2)
        percent = round((savings / total) * 100, 2) if total != 0 else 0.0
        scenarios.append(WhatIfScenario("Diet", alt_diet.title(), new_total, savings, percent))

    logger.info(
        "simulation.what_if user_id=%s month_label=%s scenario_count=%d",
        context.user_id,
        context.month_label,
        len(scenarios),
    )
    return tuple(scenarios)


def build_historical_comparison(repository: HistoricalRepository, user_id: str, total: float) -> Tuple[ComparisonPoint, ...]:
    points: List[ComparisonPoint] = []
    previous = repository.get_previous_record(user_id)
    if previous is not None:
        points.append(ComparisonPoint("Previous Month", previous.total, percentage_delta(total, previous.total)))
    baseline = repository.get_baseline_total(user_id)
    if baseline is not None:
        points.append(ComparisonPoint("Historical Avg", baseline, percentage_delta(total, baseline)))
    return tuple(points)


def build_progress_text(trend: str, comparison_points: Tuple[ComparisonPoint, ...]) -> str:
    if not comparison_points:
        return "No historical data to determine progress yet."
    entries = [f"Trend: {trend}."]
    for point in comparison_points:
        entries.append(f"{point.reference}: {point.value:.2f} kg CO2 ({point.delta_pct:+.2f}%).")
    return " ".join(entries)


# ---------------------------------------------------------------------------
# Analytics Engine
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Analytics:
    context: UserContext
    repository: HistoricalRepository
    report: AnalyticsReport = field(init=False)

    def __post_init__(self) -> None:
        transport, energy, diet, total = calculate_totals(self.context)
        breakdown = build_category_breakdown(transport, energy, diet, total)
        risk = classify_risk(total)
        improvements = build_improvement_opportunities(self.context, transport, energy, diet, total)
        priority_order = tuple(sorted(improvements, key=lambda item: item.reduction_kg, reverse=True))
        what_if_scenarios = build_what_if_scenarios(self.context, transport, energy, diet, total)
        comparison_points = build_historical_comparison(self.repository, self.context.user_id, total)
        trend = self.repository.get_trend(self.context.user_id)
        progress_text = build_progress_text(trend, comparison_points)
        object.__setattr__(
            self,
            "report",
            AnalyticsReport(
                transport,
                energy,
                diet,
                total,
                breakdown,
                risk,
                improvements,
                priority_order,
                what_if_scenarios,
                comparison_points,
                progress_text,
                trend,
            ),
        )
        logger.info(
            "analytics.generated user_id=%s month_label=%s total=%.2f",
            self.context.user_id,
            self.context.month_label,
            self.report.total,
        )

    @property
    def transport(self) -> float:
        return self.report.transport

    @property
    def energy(self) -> float:
        return self.report.energy

    @property
    def diet(self) -> float:
        return self.report.diet

    @property
    def total(self) -> float:
        return self.report.total


# ---------------------------------------------------------------------------
# Decision Engine
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DecisionEngine:
    analytics: Analytics
    recommendation: RecommendationReport = field(init=False)
    monthly_summary: MonthlySummary = field(init=False)
    priority_actions: Tuple[PriorityAction, ...] = field(init=False)

    def __post_init__(self) -> None:
        actions = self._build_priority_actions()
        object.__setattr__(self, "priority_actions", actions)
        object.__setattr__(self, "recommendation", self._build_recommendation_report(actions))
        object.__setattr__(self, "monthly_summary", self._build_monthly_summary(actions))
        logger.info(
            "decision.generated user_id=%s month_label=%s",
            self.analytics.context.user_id,
            self.analytics.context.month_label,
        )

    def _overall_assessment(self) -> str:
        total = self.analytics.total
        if total <= 50:
            return "Low monthly footprint — continue current habits with incremental improvements."
        if total <= 200:
            return "Moderate monthly footprint — targeted optimizations can yield strong gains."
        return "High monthly footprint — prioritize immediate high-impact interventions."

    def _strategy_text(self, top_category: str) -> str:
        if top_category == "Transport":
            return "Shift commuting mode (public transit, carpool, EV) and optimize routes."
        if top_category == "Energy":
            return "Improve appliance efficiency, reduce standby power, consider smart thermostats."
        return "Adopt plant-forward meals, reduce red meat frequency, choose local produce."

    def _reason_text(self, category: str) -> str:
        if category == "Transport":
            current_factor = TRANSPORT_EMISSION_FACTORS[self.analytics.context.transport_mode]
            best = min(TRANSPORT_EMISSION_FACTORS.values())
            return f"Reduce per-km emissions from {current_factor:.3f} to {best:.3f} kg/km by switching mode or EV/carsharing."
        if category == "Energy":
            current_coeff = ENERGY_COEFFICIENTS[self.analytics.context.efficiency_tier]
            best = min(ENERGY_COEFFICIENTS.values())
            return f"Improve appliance efficiency from coeff {current_coeff:.3f} to {best:.3f} kg/kWh."
        current_diet = DIET_EMISSION_FACTORS[self.analytics.context.diet_type]
        best = min(DIET_EMISSION_FACTORS.values())
        return f"Shift diet emission factor from {current_diet:.2f} to {best:.2f} kg/day by more plant-based meals."

    def _expected_text(self, reduction: float, pct: float) -> str:
        return f"Estimated reduction: {reduction:.2f} kg CO2 ({pct:.2f}%)"

    def _build_priority_actions(self) -> Tuple[PriorityAction, ...]:
        return tuple(
            PriorityAction(
                improvement.category,
                self._reason_text(improvement.category),
                self._expected_text(improvement.reduction_kg, improvement.reduction_pct),
                improvement.reduction_kg,
                improvement.reduction_pct,
                idx,
            )
            for idx, improvement in enumerate(self.analytics.report.priority_order, start=1)
        )

    def _build_recommendation_report(self, actions: Tuple[PriorityAction, ...]) -> RecommendationReport:
        highest_breakdown = max(self.analytics.report.breakdown, key=lambda item: item.kg)
        top_action = actions[0] if actions else None
        return RecommendationReport(
            overall_assessment=self._overall_assessment(),
            highest_category=highest_breakdown.category,
            highest_value_kg=highest_breakdown.kg,
            practical_strategy=self._strategy_text(highest_breakdown.category),
            estimated_improvement_kg=round(top_action.reduction_kg, 2) if top_action else 0.0,
            estimated_improvement_pct=round(top_action.reduction_pct, 2) if top_action else 0.0,
            priority_actions=tuple(action.expected for action in actions),
        )

    def _build_monthly_summary(self, actions: Tuple[PriorityAction, ...]) -> MonthlySummary:
        highest_breakdown = max(self.analytics.report.breakdown, key=lambda item: item.kg)
        biggest_opportunity = actions[0].category if actions else highest_breakdown.category
        positive_observations = tuple(
            f"{item.category} contribution is low ({item.pct:.1f}%)."
            for item in self.analytics.report.breakdown
            if item.pct <= 15.0
        )
        return MonthlySummary(
            overall_assessment=self._overall_assessment(),
            major_emission_source=highest_breakdown.category,
            biggest_opportunity=biggest_opportunity,
            positive_observations=positive_observations or ("No notable low-contribution categories.",),
            recommended_next_focus=biggest_opportunity,
            prioritized_actions=actions,
        )


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def format_border(column_widths: Sequence[int]) -> str:
    return "+" + "+".join("-" * (width + 2) for width in column_widths) + "+"


def format_table_row(cells: Sequence[str], column_widths: Sequence[int]) -> str:
    return "|" + "|".join(f" {cell.ljust(width)} " for cell, width in zip(cells, column_widths)) + "|"


def print_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    if not rows:
        return
    column_widths = [max(len(headers[i]), max(len(str(row[i])) for row in rows)) for i in range(len(headers))]
    separator = format_border(column_widths)
    print(separator)
    print(format_table_row(tuple(headers), column_widths))
    print(separator)
    for row in rows:
        print(format_table_row(tuple(str(cell) for cell in row), column_widths))
    print(separator)


def print_section_title(title: str) -> None:
    width = max(len(title) + 4, 50)
    print("+" + "-" * (width - 2) + "+")
    print(f"| {title.center(width - 4)} |")
    print("+" + "-" * (width - 2) + "+")


def print_intro() -> None:
    print_section_title("Carbon Footprint Tracker & Assistant")
    print("Designed for eco-conscious urban professionals seeking practical monthly footprint tracking, analytics, and simulations.\n")


def print_summary(transport: float, energy: float, diet: float, total: float) -> None:
    rows = [
        ("Transport", f"{transport:.2f} kg CO2"),
        ("Energy", f"{energy:.2f} kg CO2"),
        ("Diet", f"{diet:.2f} kg CO2"),
        ("Total", f"{total:.2f} kg CO2"),
    ]
    print_table(("Category", "Emission"), rows)


def print_delta_summary(comparison_points: Tuple[ComparisonPoint, ...]) -> None:
    if comparison_points:
        rows = [(point.reference, f"{point.value:.2f} kg CO2", f"{point.delta_pct:+.2f}%") for point in comparison_points]
        print_table(("Reference", "Value", "Delta"), rows)
    else:
        print("No historical records are available yet for delta comparison.")


def print_insight_report(report: RecommendationReport) -> None:
    print_section_title("Personalized Insight Report")
    print(f"Overall assessment: {report.overall_assessment}\n")
    print(f"Highest emitting category: {report.highest_category} ({report.highest_value_kg:.2f} kg CO2)\n")
    print(f"Practical strategy: {report.practical_strategy}\n")
    print(f"Estimated improvement opportunity: {report.estimated_improvement_kg:.2f} kg CO2 ({report.estimated_improvement_pct:.2f}%)\n")
    print("Priority actions:")
    for idx, action in enumerate(report.priority_actions, start=1):
        print(f"  {idx}. {action}")
    print()


def print_contribution_breakdown(breakdown: Tuple[CategoryBreakdown, ...]) -> None:
    rows = [(item.category, f"{item.kg:.2f} kg CO2", f"{item.pct:.2f}%") for item in breakdown]
    print_table(("Category", "Emission (kg)", "Share"), rows)


def print_risk_classification(risk: RiskAssessment) -> None:
    print_section_title("Risk Classification")
    print(f"Level: {risk.label}\n")
    print(f"Why: {risk.explanation}\n")


def print_improvement_potential(improvements: Tuple[ImprovementOpportunity, ...]) -> None:
    rows = [
        (
            item.category,
            f"{item.current:.2f} kg",
            f"{item.potential_total:.2f} kg",
            f"{item.reduction_kg:.2f} kg",
            f"{item.reduction_pct:.2f}%",
        )
        for item in improvements
    ]
    print_section_title("Improvement Potential")
    print_table(("Category", "Current", "Potential Total", "Reduction", "Reduction %"), rows)


def print_prioritized_actions_list(actions: Tuple[PriorityAction, ...]) -> None:
    if not actions:
        print("No prioritized actions available.")
        return
    print_section_title("Action Prioritization")
    for item in actions:
        print(f"Priority {item.priority}: {item.category}")
        print(f"  {item.expected}")
        print(f"  Reason: {item.reason}\n")


def print_progress_summary(progress_text: str) -> None:
    print_section_title("Monthly Progress Intelligence")
    print(progress_text + "\n")


def print_monthly_summary_report(summary: MonthlySummary) -> None:
    print_section_title("Personalized Monthly Summary")
    print(f"Overall assessment: {summary.overall_assessment}\n")
    print(f"Major emission source: {summary.major_emission_source}\n")
    print(f"Biggest opportunity: {summary.biggest_opportunity}\n")
    print("Positive observations:")
    for obs in summary.positive_observations:
        print(f"  - {obs}")
    print(f"Recommended focus next month: {summary.recommended_next_focus}\n")
    print("Prioritized actions summary:")
    for action in summary.prioritized_actions:
        print(f"  Priority {action.priority}: {action.category} -> {action.expected}")
    print()


def print_what_if_report(scenarios: Tuple[WhatIfScenario, ...]) -> None:
    if not scenarios:
        print("No alternative scenarios are available at this time.")
        return
    rows = [
        (
            scenario.category,
            scenario.alternative,
            f"{scenario.new_total:.2f} kg CO2",
            f"{scenario.savings:+.2f} kg",
            f"{scenario.percent:+.2f}%",
        )
        for scenario in scenarios
    ]
    print_section_title("What-If Scenario Analysis")
    print_table(("Category", "Alternative", "New Total", "Savings", "Pct"), rows)


# ---------------------------------------------------------------------------
# CLI Orchestration
# ---------------------------------------------------------------------------


def create_footprint_record(context: UserContext, totals: Tuple[float, float, float, float]) -> FootprintRecord:
    transport, energy, diet, total = totals
    return FootprintRecord(
        user_id=context.user_id,
        month_label=context.month_label,
        transport=transport,
        energy=energy,
        diet=diet,
        total=total,
    )


def validate_user_context(
    user_id: str,
    month_label: str,
    distance_km: float,
    transport_mode: str,
    electricity_kwh: float,
    efficiency_tier: str,
    diet_days: int,
    diet_type: str,
) -> UserContext:
    validated_user_id = validate_text_input(user_id, USER_ID_PATTERN, MAX_USER_ID_LENGTH)
    validated_month_label = validate_text_input(month_label, MONTH_LABEL_PATTERN, MAX_MONTH_LABEL_LENGTH)
    if transport_mode not in VALID_TRANSPORT_CHOICES:
        raise ValueError("Unsupported transport mode.")
    if efficiency_tier not in VALID_ENERGY_CHOICES:
        raise ValueError("Unsupported efficiency tier.")
    if diet_type not in VALID_DIET_CHOICES:
        raise ValueError("Unsupported diet type.")
    if distance_km < 0.0 or distance_km > MAX_DISTANCE_KM:
        raise ValueError("Transport distance outside allowed range.")
    if electricity_kwh < 0.0 or electricity_kwh > MAX_KWH:
        raise ValueError("Electricity consumption outside allowed range.")
    if diet_days < MIN_DIET_DAYS or diet_days > MAX_DIET_DAYS:
        raise ValueError("Diet tracking days outside allowed range.")
    return UserContext(
        user_id=validated_user_id,
        month_label=validated_month_label,
        distance_km=distance_km,
        transport_mode=transport_mode,
        electricity_kwh=electricity_kwh,
        efficiency_tier=efficiency_tier,
        diet_days=diet_days,
        diet_type=diet_type,
    )


def run_interactive_loop() -> None:
    while True:
        print_section_title("Input: Monthly Data")
        user_id = prompt_text(CONFIG["prompts"]["user_id"], USER_ID_PATTERN)
        month_label = prompt_text(CONFIG["prompts"]["month_label"], MONTH_LABEL_PATTERN)

        distance = parse_strict_numeric(CONFIG["prompts"]["distance"], float, 0.0, MAX_DISTANCE_KM)
        transport_mode = prompt_choice(CONFIG["prompts"]["transport_mode"], VALID_TRANSPORT_CHOICES)

        electricity_kwh = parse_strict_numeric(CONFIG["prompts"]["electricity"], float, 0.0, MAX_KWH)
        efficiency_tier = prompt_choice(CONFIG["prompts"]["efficiency"], VALID_ENERGY_CHOICES)

        diet_days = parse_strict_numeric(CONFIG["prompts"]["diet_days"], int, MIN_DIET_DAYS, MAX_DIET_DAYS)
        diet_type = prompt_choice(CONFIG["prompts"]["diet_type"], VALID_DIET_CHOICES)

        try:
            context = validate_user_context(
                user_id,
                month_label,
                distance,
                transport_mode,
                electricity_kwh,
                efficiency_tier,
                diet_days,
                diet_type,
            )
        except ValueError as error:
            logger.warning("validation.failure context error=%s", error)
            print("Input validation failed. Please re-enter the data for secure re-entry.\n")
            continue

        totals = calculate_totals(context)
        record = create_footprint_record(context, totals)
        repository.add(record)

        analytics = Analytics(context, repository)
        decision = DecisionEngine(analytics)

        print_section_title("Monthly Footprint Summary")
        print_summary(analytics.transport, analytics.energy, analytics.diet, analytics.total)
        print_delta_summary(analytics.report.comparison_points)
        print_insight_report(decision.recommendation)
        print_contribution_breakdown(analytics.report.breakdown)
        print_risk_classification(analytics.report.risk)
        print_improvement_potential(analytics.report.improvements)
        print_prioritized_actions_list(decision.priority_actions)
        print_progress_summary(analytics.report.progress_text)
        print_monthly_summary_report(decision.monthly_summary)

        run_sim = input("Run what-if simulation for transport and diet? (yes/no): ").strip().lower()
        if run_sim in {"yes", "y"}:
            print_what_if_report(analytics.report.what_if_scenarios)

        cont = input("Would you like to enter another user or month? (yes/no): ").strip().lower()
        if cont not in {"yes", "y"}:
            print_section_title("Session End")
            print("Thank you for using the Carbon Footprint Tracker & Assistant. Stay sustainable!\n")
            break


def main() -> None:
    logger.info("application.startup")
    print_intro()
    try:
        run_interactive_loop()
    except Exception as error:
        logger.exception("application.unexpected_exception %s", error)
        raise
    finally:
        logger.info("application.shutdown")


if __name__ == "__main__":
    main()
