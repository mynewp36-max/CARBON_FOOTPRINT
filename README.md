# CarbonLog Intelligence Platform

CarbonLog is an enterprise-grade carbon footprint tracking, analytics, and simulation platform designed for eco-conscious urban professionals. It features an interactive CLI utility, a modern Flask dashboard Web interface, dynamic recommended actions, What-If simulation engines, and automated testing suites.

---

## 1. System Architecture

The project is structured around a clean modular architecture separating calculations, storage repository, business logic engines, and presentation layers:

```
                  ┌──────────────────────────────────────────────┐
                  │                 Presentation                 │
                  │  CLI Loop (app.py)  │  Web App (templates/)  │
                  └───────┬──────────────────────┬───────────────┘
                          │                      │
                          ▼                      ▼
                  ┌──────────────────────────────────────────────┐
                  │               Routing & Server               │
                  │                   (web.py)                   │
                  └──────────────────────┬───────────────────────┘
                                         │
                                         ▼
                  ┌──────────────────────────────────────────────┐
                  │            Core Business Engine              │
                  │                   (app.py)                   │
                  │  ┌────────────┐  ┌─────────┐  ┌───────────┐  │
                  │  │ Validation │  │ Calculs │  │ Analytics │  │
                  │  └────────────┘  └─────────┘  └───────────┘  │
                  └──────────────────────┬───────────────────────┘
                                         │
                                         ▼
                  ┌──────────────────────────────────────────────┐
                  │              Persistence Layer               │
                  │         data/history.json (JSON disk)        │
                  └──────────────────────────────────────────────┘
```

- **Validation Engine:** Sanitizes inputs via strict regex constraints and range validations to prevent malformed queries or injection attacks.
- **Calculation Core:** Pure functions mapping Scope 1 (Direct transportation), Scope 2 (Utility purchase energy), and Scope 3 (Dietary lifecycle) footprint factors.
- **Historical Repository:** Disk-based storage with memory indexes, tracking user history, averages, baseline totals, and trend indicators.
- **Analytics & Decision Engine:** Evaluates category breakdowns, health scores, risk levels, and dynamically prioritizes strategy checklists.
- **What-If Simulation:** Interactively evaluates alternative lifestyle scenarios and estimates potential carbon reductions.

---

## 2. Project Folder Structure

```
CARBON_FOOTPRINT/
├── data/
│   └── history.json           # Repository persistence storage
├── static/
│   ├── css/
│   │   └── style.css          # Premium design tokens & visual elements
│   └── js/
│       └── app.js             # Client-side routing, Chart.js integrations
├── templates/
│   ├── layout.html            # Core layout base
│   ├── index.html             # Input ledger & calculator page
│   ├── dashboard.html         # Executive analytics dashboard
│   ├── history.html           # Auditable ledger page
│   ├── about.html             # Methodology & factors explanation
│   ├── 404.html               # Custom 404 handler page
│   └── 500.html               # Custom 500 handler page
├── tests/
│   ├── conftest.py            # Test configurations & database isolation
│   ├── test_routes.py         # Route templates & fallback tests
│   ├── test_api.py            # Validation API tests
│   └── test_engine.py         # Unit tests for calculations & repository
├── Dockerfile                 # Production Cloud Run container build
├── .dockerignore              # Deployment environment exclusions
├── requirements.txt           # Production dependencies (Flask, gunicorn)
├── app.py                     # CLI Orchestrator & Business calculation engine
├── README.md                  # System documentation
└── web.py                     # Web App runner & API routing gateway
```

---

## 3. Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/mynewp36-max/CARBON_FOOTPRINT.git
   cd CARBON_FOOTPRINT
   ```
2. **Install dependencies:**
   No external dependencies are required for the CLI loop. For Web App and testing:
   ```bash
   pip install -r requirements.txt
   pip install pytest pytest-cov
   ```

---

## 4. Execution Guidelines

### Running the CLI Loop
Launch the CLI loop from the project root to run interactive prompts:
```bash
python app.py
```

### Running the Web Application
Launch the Flask development server locally:
```bash
python web.py
```
Then navigate to `http://127.0.0.1:8080` in your web browser.

---

## 5. Automated Testing Suite

We have built a comprehensive testing suite under the `tests/` directory with **93% total code coverage**, ensuring route rendering correctness, validation edge cases, and calculation precision are fully checked.

### Run all tests:
```bash
python -m pytest tests/
```

### Run tests with coverage reports:
```bash
python -m pytest --cov=app --cov=web tests/
```

---

## 6. API Reference Spec

### GET `/health`
Returns system status. Useful for container deployment health probes.
- **Response (200 OK):**
  ```json
  {"status": "healthy"}
  ```

### POST `/calculate`
Performs footprint calculations and persists a new history record.
- **Request Payload:**
  ```json
  {
    "user_id": "test_user",
    "month_label": "2026-06",
    "distance_km": 150.0,
    "transport_mode": "petrol car",
    "electricity_kwh": 200.0,
    "efficiency_tier": "high efficiency",
    "diet_days": 30,
    "diet_type": "vegan"
  }
  ```
- **Response (200 OK):**
  Fully populated JSON analytics payload containing category breakdowns, risk explanations, and recommendations.

### POST `/what-if`
Returns simulated scenarios comparing the current baseline configuration against lower-emission alternatives.
- **Request Payload:**
  ```json
  {"user_id": "test_user"}
  ```
- **Response (200 OK):**
  List of positive-savings alternative scenarios (e.g., switching to EV or vegetarian).

---

## 7. Production Deployment (GCP Cloud Run)

You can build and deploy the container image directly to Google Cloud using the Google Cloud SDK:

1. **Login and initialize CLI credentials:**
   ```bash
   gcloud init
   ```
2. **Set your active Google Cloud Project ID:**
   ```bash
   gcloud config set project [YOUR_PROJECT_ID]
   ```
3. **Deploy from source code:**
   ```bash
   gcloud run deploy carbonlog --source . --region us-central1 --allow-unauthenticated
   ```
   *This command uses Cloud Build to compile your Docker image, pushes it to Google Artifact Registry, and deploys it on Cloud Run.*
