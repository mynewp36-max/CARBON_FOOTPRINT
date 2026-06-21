from __future__ import annotations
import os
from typing import Any, Dict, List
from datetime import datetime
from flask import Flask, render_template, request, jsonify, abort, session
from app import TRANSPORT_EMISSION_FACTORS, ENERGY_COEFFICIENTS, DIET_EMISSION_FACTORS
# Import the production engine (do not modify app.py)
from app import (
    Analytics,
    DecisionEngine,
    UserContext,
    build_what_if_scenarios,
    create_footprint_record,
    repository,
    validate_user_context,
    FootprintRecord,
)

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "carbonlog_intelligence_vault_secure_key_2026")
app.config["JSON_SORT_KEYS"] = False
last_context_by_user: Dict[str, UserContext] = {}


@app.context_processor
def inject_current_year() -> Dict[str, int]:
    return {"current_year": datetime.now().year}


@app.route("/health", methods=["GET"])
def health() -> Any:
    """Lightweight health probe endpoint for Google Cloud Run."""
    return jsonify({"status": "healthy"}), 200


def _serialize_breakdown(breakdown: Any) -> List[Dict[str, Any]]:
    return [
        {"category": item.category, "kg": item.kg, "pct": item.pct} for item in breakdown
    ]


def _serialize_improvements(improvements: Any) -> List[Dict[str, Any]]:
    return [
        {
            "category": i.category,
            "current": i.current,
            "potential_total": i.potential_total,
            "reduction_kg": i.reduction_kg,
            "reduction_pct": i.reduction_pct,
        }
        for i in improvements
    ]


def _serialize_priority_actions(actions: Any) -> List[Dict[str, Any]]:
    return [
        {
            "category": a.category,
            "reason": a.reason,
            "expected": a.expected,
            "reduction_kg": a.reduction_kg,
            "reduction_pct": a.reduction_pct,
            "priority": a.priority,
        }
        for a in actions
    ]


def _serialize_what_if(scenarios: Any) -> List[Dict[str, Any]]:
    return [
        {
            "category": s.category,
            "alternative": s.alternative,
            "new_total": s.new_total,
            "savings": s.savings,
            "percent": s.percent,
        }
        for s in scenarios
    ]


def _analytics_to_dict(analytics: Analytics) -> Dict[str, Any]:
    r = analytics.report
    return {
        "transport": r.transport,
        "energy": r.energy,
        "diet": r.diet,
        "total": r.total,
        "breakdown": _serialize_breakdown(r.breakdown),
        "risk": {"label": r.risk.label, "explanation": r.risk.explanation},
        "improvements": _serialize_improvements(r.improvements),
        "priority_order": _serialize_improvements(r.priority_order),
        "what_if": _serialize_what_if(r.what_if_scenarios),
        "comparison_points": [
            {"reference": cp.reference, "value": cp.value, "delta_pct": cp.delta_pct}
            for cp in r.comparison_points
        ] if r.comparison_points else [
            {"reference": "Baseline Limit", "value": 0.0, "delta_pct": 0.0}
        ],
        "progress_text": r.progress_text,
        "trend": r.trend,
    }


@app.route("/", methods=["GET"])
def index() -> Any:
    from app import VALID_TRANSPORT_CHOICES, VALID_DIET_CHOICES, VALID_ENERGY_CHOICES

    return render_template(
        "index.html",
        transport_choices=VALID_TRANSPORT_CHOICES,
        diet_choices=VALID_DIET_CHOICES,
        energy_choices=VALID_ENERGY_CHOICES,
    )


@app.route("/dashboard", methods=["GET"])
def dashboard() -> Any:
    user_id = (
        request.args.get("user_id")
        or session.get("current_user")
        or ""
    ).strip()
    
    # Fetch history from repository
    raw_history = repository.get_history(user_id) if user_id else []
    
    # Check if history is empty
    if not raw_history:
        fallback_month = datetime.now().strftime("%B %Y")
        latest = FootprintRecord(
            user_id=user_id,
            month_label=fallback_month,
            transport=0.0,
            energy=0.0,
            diet=0.0,
            total=0.0
        )
        previous = None
        history_records = [
            {
                "month_label": latest.month_label,
                "transport": latest.transport,
                "energy": latest.energy,
                "diet": latest.diet,
                "total": latest.total
            }
        ]
    else:
        latest = raw_history[-1]
        previous = raw_history[-2] if len(raw_history) >= 2 else None
        history_records = [
            {
                "month_label": r.month_label,
                "transport": r.transport,
                "energy": r.energy,
                "diet": r.diet,
                "total": r.total
            } for r in raw_history
        ]
    
    # Get values or zeros
    latest_transport = latest.transport
    latest_energy = latest.energy
    latest_diet = latest.diet
    latest_total = latest.total

    # Calculate percentages
    total_divider = latest_total if latest_total > 0.0 else 1.0
    transport_pct = round((latest_transport / total_divider) * 100, 1)
    energy_pct = round((latest_energy / total_divider) * 100, 1)
    diet_pct = round((latest_diet / total_divider) * 100, 1)

    # Compute dynamic trends and change percentages
    def get_trend_and_change(current_val, prev_val):
        if prev_val is None or prev_val == 0.0:
            return "Stable", "0.0%"
        diff = current_val - prev_val
        diff_pct = (diff / prev_val) * 100.0
        trend = "Down" if diff_pct < -2.0 else ("Up" if diff_pct > 2.0 else "Stable")
        prefix = "+" if diff_pct > 0 else ""
        return trend, f"{prefix}{diff_pct:.1f}%"

    monthly_trend, monthly_change = get_trend_and_change(latest_total, previous.total if previous else None)
    transport_trend, transport_change = get_trend_and_change(latest_transport, previous.transport if previous else None)
    energy_trend, energy_change = get_trend_and_change(latest_energy, previous.energy if previous else None)
    diet_trend, diet_change = get_trend_and_change(latest_diet, previous.diet if previous else None)

    # Risk level classification: 0-40 = Low, 41-70 = Moderate, 71+ = High
    def get_risk_label(total):
        if total <= 40.0:
            return "Low"
        elif total <= 70.0:
            return "Moderate"
        else:
            return "High"

    risk_level = get_risk_label(latest_total)
    
    # Health Score: 100 - (total / 2), clamped between 0 and 100
    health_score = max(0, min(100, int(100 - (latest_total / 2.0))))

    # Source comparison
    sources = [
        ("Transport", latest_transport),
        ("Energy", latest_energy),
        ("Diet", latest_diet)
    ]
    if latest_total > 0.0:
        highest_source = max(sources, key=lambda x: x[1])[0]
    else:
        highest_source = "None"

    # AI Insight text based on primary driver
    if highest_source == "Transport":
        top_insight = "Transportation is your primary emission source. Shifting commuting modes (public transit, EV, or carpool) will yield the highest impact."
    elif highest_source == "Energy":
        top_insight = "Electricity consumption is your primary driver. Improving appliance efficiency, reducing standby loads, or shifting to solar would help."
    elif highest_source == "Diet":
        top_insight = "Dietary footprint is your primary emission category. Integrating more plant-based meals and reducing meat-heavy portions is advised."
    else:
        top_insight = "No carbon footprint recorded yet. Use the calculator to begin tracking."

    # Savings: total * 0.18
    savings = round(latest_total * 0.18, 1)
    
    # Annual Projection: total * 12
    annual_projection = round(latest_total * 12.0, 1)

    # Progress Bars (dynamic indicators, e.g., carbon efficiency progress)
    monthly_progress = health_score
    transport_progress = max(0, min(100, int(100 - (latest_transport * 0.5))))
    energy_progress = max(0, min(100, int(100 - (latest_energy * 0.5))))
    diet_progress = max(0, min(100, int(100 - (latest_diet * 0.5))))

    # Dynamic recommendations sorted by reduction potential (largest reduction first)
    recs_list = [
        {
            "icon": "truck",
            "title": "Optimize transit commuting",
            "description": "Shift to public transit, carpooling, or electric vehicle charging.",
            "reduction_val": latest_transport * 0.4,
            "reduction": f"-{round(latest_transport * 0.4, 1)} kg" if latest_transport > 0 else "0.0 kg",
            "impact": "High" if highest_source == "Transport" else "Medium"
        },
        {
            "icon": "zap",
            "title": "Improve grid energy efficiency",
            "description": "Swap to LED lighting and upgrade kitchen appliances to high-efficiency ratings.",
            "reduction_val": latest_energy * 0.25,
            "reduction": f"-{round(latest_energy * 0.25, 1)} kg" if latest_energy > 0 else "0.0 kg",
            "impact": "High" if highest_source == "Energy" else "Medium"
        },
        {
            "icon": "leaf",
            "title": "Refine dietary footprint",
            "description": "Increase plant-based meals and reduce meat-heavy portions.",
            "reduction_val": latest_diet * 0.3,
            "reduction": f"-{round(latest_diet * 0.3, 1)} kg" if latest_diet > 0 else "0.0 kg",
            "impact": "High" if highest_source == "Diet" else "Medium"
        }
    ]
    recs_list.sort(key=lambda x: x["reduction_val"], reverse=True)

    recent_activity = []
    if raw_history:
        for r in reversed(raw_history[-3:]):
            recent_activity.append({
                "timestamp": r.month_label,
                "category": "Record Entry",
                "description": f"Logged monthly footprint with total emissions of {r.total:.1f} kg CO2e."
            })
    else:
        recent_activity.append({
            "timestamp": latest.month_label,
            "category": "Fallback Initialization",
            "description": "Zero emission footprint initialized. Ready for user calculation."
        })

    return render_template(
        "dashboard.html",
        last_updated=datetime.now().strftime("%b %d"),
        month_label=latest.month_label,
        kpis={
            "monthly_carbon": f"{latest_total:.1f}",
            "monthly_trend": monthly_trend,
            "monthly_change": monthly_change,
            "monthly_progress": monthly_progress,
            "transport": f"{latest_transport:.1f}",
            "transport_trend": transport_trend,
            "transport_change": transport_change,
            "transport_progress": transport_progress,
            "energy": f"{latest_energy:.1f}",
            "energy_trend": energy_trend,
            "energy_change": energy_change,
            "energy_progress": energy_progress,
            "diet": f"{latest_diet:.1f}",
            "diet_trend": diet_trend,
            "diet_change": diet_change,
            "diet_progress": diet_progress,
            "transport_pct": transport_pct,
            "energy_pct": energy_pct,
            "diet_pct": diet_pct,
        },
        breakdown=[
            {"category": "Transport", "kg": latest_transport, "pct": transport_pct},
            {"category": "Energy", "kg": latest_energy, "pct": energy_pct},
            {"category": "Diet", "kg": latest_diet, "pct": diet_pct},
        ],
        recommendations=recs_list,
        recent_activity=recent_activity,
        ai={
            "health_score": health_score,
            "risk_level": risk_level,
            "top_insight": top_insight,
            "highest_source": highest_source,
            "estimated_reduction": savings,
            "savings": savings,
            "annual_projection": annual_projection,
        },
        history_records=history_records if raw_history else []
    )


@app.route("/calculate", methods=["POST"])
def calculate() -> Any:
    payload = request.get_json(silent=True)
    if payload is None:
        abort(400, description="Invalid JSON payload")

    required_fields = [
        "user_id",
        "month_label",
        "distance_km",
        "transport_mode",
        "electricity_kwh",
        "efficiency_tier",
        "diet_days",
        "diet_type",
    ]
    for field in required_fields:
        if field not in payload:
            abort(400, description=f"Missing required field: {field}")

    try:
        user_id = str(payload["user_id"]).strip()
        month_label = str(payload["month_label"]).strip()
        distance_km = float(payload["distance_km"])
        transport_mode = str(payload["transport_mode"]).strip()
        electricity_kwh = float(payload["electricity_kwh"])
        efficiency_tier = str(payload["efficiency_tier"]).strip()
        diet_days = int(payload["diet_days"])
        diet_type = str(payload["diet_type"]).strip()

        context = validate_user_context(
            user_id,
            month_label,
            distance_km,
            transport_mode,
            electricity_kwh,
            efficiency_tier,
            diet_days,
            diet_type,
        )
    except ValueError as error:
        abort(400, description=str(error))
    except Exception:
        abort(400, description="Invalid input types")

    previous = repository.get_last_record(context.user_id)
    baseline = repository.get_baseline_total(context.user_id)
    analytics = Analytics(context, repository)
    record = create_footprint_record(
        context,
        (analytics.transport, analytics.energy, analytics.diet, analytics.total),
    )
    repository.add(record)
    session["current_user"] = context.user_id
    last_context_by_user[context.user_id] = context
    history_labels = [record.month_label for record in repository.get_history(context.user_id)]
    history_values = [record.total for record in repository.get_history(context.user_id)]

    decision = DecisionEngine(analytics)
    response = {
        "analytics": _analytics_to_dict(analytics),
        "history_summary": {
            "previous_total": previous.total if previous else 0.0,
            "historical_average": baseline if baseline is not None else 0.0,
            "trend_labels": history_labels if history_labels else [record.month_label],
            "trend_values": history_values if history_values else [record.total],
        },
        "recommendation": {
            "overall_assessment": decision.recommendation.overall_assessment,
            "highest_category": decision.recommendation.highest_category,
            "highest_value_kg": decision.recommendation.highest_value_kg,
            "practical_strategy": decision.recommendation.practical_strategy,
            "estimated_improvement_kg": decision.recommendation.estimated_improvement_kg,
            "estimated_improvement_pct": decision.recommendation.estimated_improvement_pct,
            "priority_actions": list(decision.recommendation.priority_actions),
        },
        "monthly_summary": {
            "overall_assessment": decision.monthly_summary.overall_assessment,
            "major_emission_source": decision.monthly_summary.major_emission_source,
            "biggest_opportunity": decision.monthly_summary.biggest_opportunity,
            "positive_observations": list(decision.monthly_summary.positive_observations),
            "recommended_next_focus": decision.monthly_summary.recommended_next_focus,
        },
    }

    return jsonify(response)


@app.route("/history", methods=["GET"])
def history() -> Any:
    user_id = (
        request.args.get("user_id")
        or session.get("current_user")
        or ""
    ).strip()
    if not user_id:
        return render_template("history.html", records=[], user_id=None)

    records = repository.get_history(user_id)
    recs = [
        {
            "user_id": r.user_id,
            "month_label": r.month_label,
            "transport": r.transport,
            "energy": r.energy,
            "diet": r.diet,
            "total": r.total,
        }
        for r in records
    ]
    return render_template("history.html", records=recs, user_id=user_id)


@app.route("/what-if", methods=["POST"])
def what_if() -> Any:
    payload = request.get_json(silent=True)
    if payload is None:
        abort(400, description="Invalid JSON payload")

    user_id = str(payload.get("user_id", "")).strip()
    if not user_id:
        abort(400, description="Missing required field: user_id")

    if user_id not in last_context_by_user:
        abort(400, description="No stored inputs available for this user. Submit the form first.")

    month_label = str(payload.get("month_label", last_context_by_user[user_id].month_label)).strip()
    context = last_context_by_user[user_id]
    context = UserContext(
        user_id=context.user_id,
        month_label=month_label,
        distance_km=context.distance_km,
        transport_mode=context.transport_mode,
        electricity_kwh=context.electricity_kwh,
        efficiency_tier=context.efficiency_tier,
        diet_days=context.diet_days,
        diet_type=context.diet_type,
    )

    analytics = Analytics(context, repository)
    scenarios = build_what_if_scenarios(
        context,
        analytics.transport,
        analytics.energy,
        analytics.diet,
        analytics.total,
    )

    return jsonify(
        {
            "scenarios": [
                {
                    "category": s.category,
                    "alternative": s.alternative,
                    "new_total": s.new_total,
                    "savings": s.savings,
                    "percent": s.percent,
                }
                for s in scenarios
                if s.savings > 0.0
            ]
        }
    )


@app.route("/about", methods=["GET"])
def about() -> Any:
    return render_template("about.html")


@app.errorhandler(404)
def not_found(error: Any) -> Any:
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(error: Any) -> Any:
    return render_template("500.html", error=str(error)), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)
