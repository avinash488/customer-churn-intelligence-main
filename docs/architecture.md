# Architecture

## Data flow

```
data/raw/telco_churn.csv
        |  src/db_setup.py + sql/01, 02
        v
db/churn.db   raw_customers (text)  ->  customers (typed, constrained)  ->  vw_customer_features
        |
        |-- sql/03, 04 via src/run_queries.py        business queries and segmentation
        v
src/feature_engineering.py     deterministic features + the preprocessor (inside the Pipeline)
        |
        v
src/model_training.py          split (80/20, stratified, seed 42) and baseline comparison
src/model_tuning.py            tuning, threshold, model choice
        |                        -> models/final_model.joblib, model_metadata.json
        |                        -> models/oof_predictions.csv, tuning_params.json
        |                        -> models/experiments.jsonl (one record per run)
        v
src/model_evaluation.py        one test-set evaluation, plots, reports/model_evaluation.md
src/prediction.py              inference only: score customers, assign risk tier
src/explainability.py          SHAP values -> data/processed/scored_customers.csv, shap_values.csv
src/ai_recommendations.py      rule engine, optional LLM (NVIDIA or Anthropic), labelled output
        |
        +--> dashboard/app.py          15 pages, reads saved files only (no training at runtime)
        +--> api/main.py               REST scoring API (FastAPI), rule-based recommendations
```

## Layers

| Layer | Files | Responsibility |
|---|---|---|
| Configuration | `src/config.py` | Paths, seed, tuning settings, business assumptions |
| Data | `sql/`, `db_setup.py`, `data_preprocessing.py` | Raw and clean tables, validation, loading |
| Features | `feature_engineering.py` | Deterministic features; learned transforms live in the pipeline |
| Training | `model_training.py`, `model_tuning.py`, `experiment_log.py` | Split, comparison, tuning, threshold, selection, run history |
| Evaluation | `model_evaluation.py`, `business_metrics.py`, `model_card.py` | Test metrics, curves, calibration, net benefit |
| Inference | `prediction.py`, `batch_scoring.py`, `upload_validation.py` | Load artifacts, validate input, score, risk tiers |
| Explainability | `explainability.py` | SHAP, grouped drivers, plain-language descriptions |
| Recommendations | `ai_recommendations.py` | Facts, rules, optional LLM, source labels |
| Analysis | `campaign.py`, `whatif.py`, `subgroups.py`, `survival.py`, `personas.py`, `model_comparison.py`, `drift.py` | Business simulators, fairness check, survival, segments, monitoring |
| Reporting | `report_builder.py` | PDF and Excel reports |
| Serving | `api_service.py`, `api/` | Scoring service and its REST wrapper |
| Presentation | `dashboard/` | One module per page, shared styling and helpers |
| Quality | `tests/`, `.github/workflows/`, `Dockerfile` | Tests, CI, container |

## Key decisions

| Decision | Reason |
|---|---|
| SQLite with standard SQL | No setup; queries port to PostgreSQL |
| Raw layer plus clean layer | Cleaning can be rebuilt without re-downloading; constraints stop bad data |
| One scikit-learn `Pipeline` | Scaling and encoding fit on training folds only, so no leakage |
| Test set used once | Honest final score; model and threshold fixed beforehand |
| Threshold from net benefit, not 0.5 | An offer costs far less than the value of a saved customer |
| No class weights | Keeps probabilities calibrated for revenue at risk |
| `monthly_charges` and `total_charges` not model inputs | Collinear with tenure, internet type and add-ons; gave misleading coefficients |
| Rule engine is the default recommender | Works offline and never invents facts; an LLM is an optional upgrade with fallback |
| The LLM only writes recommendation text | Probabilities and SHAP drivers always come from the model; the customer ID is not sent |
| Dashboard reads saved files | Fast, and the model shown is exactly the evaluated one |
| Comparison uses out-of-fold predictions | Honest on training data; the test set stays untouched |
| Every page and import is tested | A page that is not opened can hide a typo (this happened once) |

## Artifacts

| File | Produced by | Used by |
|---|---|---|
| `models/final_model.joblib`, `model_metadata.json` | `model_tuning` | prediction, explainability, dashboard, API |
| `models/oof_predictions.csv`, `tuning_params.json`, `tuning_summary.csv` | `model_tuning` | Model Comparison, Monitoring |
| `models/experiments.jsonl` | `model_tuning`, `experiment_log --backfill` | Monitoring |
| `data/processed/scored_customers.csv`, `shap_values.csv` | `explainability` | recommendations, dashboard |
| `reports/model_evaluation.md`, `reports/figures/` | `model_evaluation`, EDA, SHAP | README, Model Card |

## Running and verifying

The pipeline is deterministic (fixed seeds): deleting `db/`, `models/` and `data/processed/` and re-running the README commands reproduces the same model, threshold and metrics. GitHub Actions runs the tests, then builds the Docker image, runs the tests inside it, starts the dashboard and API containers and scores one customer.