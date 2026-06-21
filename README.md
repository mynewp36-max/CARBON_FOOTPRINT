# Carbon Footprint Tracker & Assistant

## Project Overview
This repository contains a production-ready Python CLI application for tracking monthly carbon emissions across transportation, energy, and diet. It delivers secure input validation, historical tracking, analytics, and personalized recommendations for users who want a practical way to understand and reduce their footprint.

## Problem Statement
Many individuals lack a lightweight, trustworthy mechanism to quantify and compare monthly carbon emissions across key lifestyle categories. This project addresses that gap by offering an interactive terminal-based solution with analytics, scenario simulation, and decision support.

## Features
- Monthly carbon footprint calculation for transport, energy, and diet
- Interactive CLI input flow with robust validation
- Historical tracking by user ID and monthly label
- Risk classification and trend analysis
- What-if scenario simulation for transport and diet alternatives
- Personalized recommendation engine and prioritized actions
- Structured, production-ready Python implementation

## Architecture Overview
The application is organized into clear functional layers:
- Validation engine: secures and sanitizes user inputs
- Calculation core: computes transport, energy, diet, and total emissions
- Repository layer: stores in-memory historical records per user
- Analytics engine: produces breakdowns, risk assessment, and comparisons
- Decision engine: generates recommendations and monthly summaries
- Rendering layer: prints structured CLI reports and tables

## Folder Structure
```
CARBON_FOOTPRINT/
├─ app.py
├─ README.md
```

## Technologies Used
- Python 3
- Standard library modules: `logging`, `re`, `dataclasses`, `types`, `typing`

## Installation
1. Install Python 3 if it is not already available.
2. Clone the repository or download the project files.
3. Open a terminal in the repository root.

No additional dependencies are required beyond the Python standard library.

## Running Instructions
From the repository root, run:
```bash
python app.py
```
Then follow the interactive prompts to enter monthly data and review analytics.

## Example Workflow
1. Start the application.
2. Enter a stable user ID and month label.
3. Provide monthly transport distance, transport mode, electricity usage, efficiency tier, diet days, and diet type.
4. Review the footprint summary, risk assessment, and recommendations.
5. Optionally run the what-if simulation for alternate transport and diet scenarios.
6. Continue with another month or exit.

## Example CLI Screenshots
- Screenshot: Monthly footprint summary
- Screenshot: Risk classification and recommendations
- Screenshot: What-if scenario analysis

## Validation Features
- Strict text validation for user IDs and month labels
- Sanitized numeric input parsing for int/float values
- Choice validation for transport mode, efficiency tier, and diet type
- Range enforcement for distance, electricity consumption, and diet tracking days

## Security Features
- Input sanitization prevents invalid or malformed values
- Structured validation reduces risk of injection through terminal input
- Immutable data models using `dataclasses(frozen=True)` for core records
- Minimal external surface area with no third-party dependencies

## Analytics Features
- Emission breakdown by category and share percentage
- Risk tier classification for monthly totals
- Historical comparison to previous month and average usage
- Progress text summarization and trend detection

## Historical Tracking
- Stores in-memory records per user ID
- Computes running averages and historical baselines
- Identifies best and worst monthly totals for user context
- Preserves previous month comparison for progress evaluation

## What-if Simulation
- Evaluates alternative transport modes and diet profiles
- Reports simulated total emissions, savings, and percentage impact
- Helps users understand practical reduction opportunities

## Personalized Recommendation Engine
- Prioritizes highest-emission categories
- Generates actionable strategies for transport, energy, and diet
- Produces a monthly summary with recommended next focus areas
- Includes prioritized action items and estimated improvements

## Code Quality Highlights
- Clean separation of concerns across validation, calculations, repository, analytics, decision-making, and rendering
- Immutable domain models for safer state handling
- Logging for observability and troubleshooting
- Strict runtime validation and error handling
- Human-readable CLI output with structured tables and summaries

## Future Scope
- Persist historical data to disk or database storage
- Add configurable emission factors and local metrics
- Support export of reports to CSV or JSON formats
- Introduce a web or desktop user interface
- Extend analytics to additional lifestyle categories

## License
This project is provided under the MIT License.

## Author
Created and maintained by a production-focused engineering practitioner.
