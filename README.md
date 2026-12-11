# Session Duration & Energy Consumption Prediction

Predicting how long a charging session will last and how much energy it will deliver, from the charger type, the time and the customer's past behaviour, with a real-time prediction API mockup and operational use cases.

## The Question

Can the length and the energy of a charging session be predicted at the moment the customer plugs in? This project builds and tests a random forest and an XGBoost model on 294,024 sessions, compares them with simple averages, measures which features matter, gives every prediction a likely range, wraps the model in a prediction API mockup, and applies it to three operational examples: choosing a charger, forecasting station energy and flagging unusual sessions. Only information known at the start of a session is used. The duration, energy and cost of the session itself are never used to predict it.

## Repo Structure

```
├── notebooks/        → full analysis notebook
├── output/           → CSV outputs, model files, API files and chart images
├── dashboard/        → Power BI .pbix file + page screenshots
├── slides/           → presentation deck
└── documentation/    → project documentation and insight summary
```

## Data

The source is the EV charging dataset: `stations` (33 stations in 9 regions), `chargers` (199 chargers: 95 rated 50 kW, 69 rated 150 kW and 35 rated 300 kW) and `sessions` (294,024 sessions from 8,000 customers, January 2022 to December 2024). The raw file is not included in this repo. It is hosted as a Kaggle Dataset: https://www.kaggle.com/datasets/sanyazuberi/ev-charging-raw-dataset.

There are no missing values in the modelling columns, and the duration equals the end time minus the start time for every session. A session lasts 35.1 minutes on average (15 to 60) and delivers 47.0 kWh on average (21.7 to 80.0).

Output files (in `output/`):
- `model_metrics.csv`: MAE, RMSE and R² of every model, for duration and for energy
- `feature_importance.csv`: permutation importance and gain share of each feature group
- `error_by_charger_type.csv`: XGBoost error by charger type
- `prediction_range_coverage.csv` and `prediction_intervals.csv`: the prediction range limits and the share of test sessions that fall inside them
- `other_feature_gaps.csv`: the largest gap in the average duration and energy between categories of each other feature, inside a charger type
- `test_predictions.csv`: predicted and actual duration and energy for the 84,061 test sessions
- `usecase_charger_comparison.csv`, `usecase_station_day_forecast.csv` and `usecase_flagged_sessions.csv`: the three operational examples
- `xgb_duration.json`, `xgb_energy.json`, `rf_duration.joblib` and `rf_energy.joblib`: the trained models
- `predictor.py` and `api_app.py`: the prediction logic and the FastAPI service
- `feature_columns.json`, `history_defaults.json`, `charger_lookup.csv` and `customer_state.csv`: the lookups the API needs at prediction time
- `api_sample_requests.json` and `api_sample_responses.json`: example API calls
- `kpi_summary.json`: headline figures
- `figures/`: the 5 charts saved by the notebook

## How the Analysis Was Done

- **Start-of-session features.** Charger type, region (from the station), user type, payment method, hour, day of week, month and a weekend flag, plus customer history. 28 numeric columns in total after the categories are turned into 0/1 columns.
- **Customer history features.** For each session: the number of the customer's earlier sessions, the average energy and duration of those sessions and the days since the last one. Only sessions that started earlier are used, so nothing from the future leaks in. A customer's first session gets the training-period averages and a flag.
- **Time-based split.** The models are trained on the 209,963 sessions before 1 July 2024 and tested on the 84,061 sessions from 1 July to 31 December 2024.
- **Baselines.** The overall average, and the charger-type average (each charger type predicts its own average). A real model has to beat the second one.
- **Models.** A random forest (60 trees, at least 100 sessions per leaf) and XGBoost (small trees, depth 3), one of each for duration and for energy. XGBoost adds trees only while the error on January to June 2024 (held back from training) keeps improving, which chose 157 trees for duration and 138 for energy.
- **Accuracy metrics.** Mean absolute error (MAE, the typical miss), root mean squared error (RMSE) and R² (the share of the variation explained), on the test period, overall and by charger type and time-of-day tier.
- **Feature importance.** Each group of features is shuffled in turn on 30,000 test sessions and the rise in the error is measured (permutation importance). XGBoost gain importance is shown for comparison.
- **Prediction ranges.** The 10th to 90th percentile of the model's errors on the held-back January to June 2024 sessions, by charger type, added to a prediction. About 80% of sessions should fall inside.
- **Real-time API mockup.** A predictor class and a FastAPI service. A request needs the charger ID, start time, user type and payment method. The charger type and region are looked up from the charger ID, and the customer history from a stored table.
- **Use cases.** Charger comparison (average duration, energy and delivery rate), a station-day energy forecast (predicted energy added up for each station and day, compared with actual) and unusual-session flags (duration or energy outside the 0.5th to 99.5th percentile of the model's errors).

## Key Findings

- **The charger type explains almost everything.** On its own it explains 96% of session duration and 94% of energy delivered. A 50 kW session lasts 49.5 minutes and delivers 33.0 kWh, a 150 kW session 24.5 minutes and 49.0 kWh, and a 300 kW session 19.5 minutes and 75.5 kWh. Inside a charger type the spread is small: 1.7 to 3.3 minutes and 3.0 to 5.4 kWh.
- **No other feature moves the targets.** Inside a charger type, the largest gap between categories is 0.56 kWh and 0.29 minutes for the hour of day, and under 0.25 kWh and 0.15 minutes for region, day of week, month, year, user type and payment method.
- **Customers, chargers and stations have no consistent habit.** The correlation between two halves of a customer's or charger's sessions is between -0.02 and 0.00, so a customer who charged slowly before is no more likely to do so again.
- **The models are accurate but only match a simple average.** Random forest and XGBoost reach a typical miss of 2.0 minutes and 3.2 kWh (R² 0.9639 for duration and 0.9371 for energy). The charger-type average gets the same result, and the differences are under 0.2%. The overall average misses by 13 minutes and 13 kWh.
- **Only the charger type matters in the models.** Shuffling it raises the test error by 12.8 minutes and 13.9 kWh. Shuffling any other group changes the error by 0.001 or less, and the charger type holds 99.5% of the XGBoost importance for duration and 99.6% for energy.
- **The error is the same at every time of day,** at 2.0 minutes and 3.2 kWh in the peak, shoulder and off-peak hours. By charger type, duration is off by 2.7 minutes on 50 kW, 1.4 on 150 kW and 1.4 on 300 kW, and energy by 2.4, 3.6 and 4.5 kWh.
- **Knowing the duration would help energy,** cutting the error from 3.20 to 2.02 kWh (about 37%), because a session delivers about 80% of the rated power for as many hours as it lasts. The duration is not known at the start, so the start-of-session model cannot use it.
- **The prediction ranges are accurate.** 78.7% to 81.5% of test sessions fall inside their range, against the 80% target.
- **Energy on 300 kW chargers is capped.** 39.8% of 300 kW sessions stop at exactly 80 kWh, which makes their energy range lopsided.

## Model Accuracy (Test Period, July to December 2024)

| Target | Model | MAE | RMSE | R² |
|---|---|---|---|---|
| Duration (min) | Overall average | 13.34 | 13.75 | -0.002 |
| Duration (min) | Charger-type average | 2.00 | 2.61 | 0.9639 |
| Duration (min) | Random forest | 2.00 | 2.61 | 0.9638 |
| Duration (min) | XGBoost | 2.00 | 2.61 | 0.9639 |
| Energy (kWh) | Overall average | 13.43 | 16.30 | -0.003 |
| Energy (kWh) | Charger-type average | 3.20 | 4.08 | 0.9371 |
| Energy (kWh) | Random forest | 3.20 | 4.09 | 0.9369 |
| Energy (kWh) | XGBoost | 3.20 | 4.08 | 0.9371 |

A first version of XGBoost without the early-stopping rule did worse than the charger-type average on energy (R² 0.915 against 0.937), because it fitted noise in the extra features. A first version of the prediction ranges calibrated on training errors covered only 63% of 300 kW energy sessions, which is why the ranges are now calibrated on held-back sessions.

## Prediction Ranges

| Charger type | Duration range | Energy range | Test sessions inside (duration, energy) |
|---|---|---|---|
| 50 kW | -4.4 to +4.5 min | -3.9 to +3.8 kWh | 79.9%, 79.7% |
| 150 kW | -2.5 to +2.5 min | -5.7 to +5.9 kWh | 78.7%, 80.1% |
| 300 kW | -2.5 to +2.5 min | -8.1 to +4.7 kWh | 79.9%, 81.5% |

## Real-Time Prediction API Mockup

`api_app.py` is a FastAPI service with a health check (`GET /health`) and a prediction endpoint (`POST /predict`). A request needs a charger ID, a start time, a user type and a payment method. The customer ID and a price per kWh are optional.

Example request:

```json
{
  "charger_id": "STN_001_CH_01",
  "customer_id": "CUST_00001",
  "start_time": "2025-01-14 13:00",
  "user_type": "fleet",
  "payment_method": "app",
  "price_per_kwh": 0.64
}
```

Example response (the latency varies with the machine):

```json
{
  "model_version": "1.0",
  "charger_id": "STN_001_CH_01",
  "charger_type": "DC_50kW",
  "station_id": "STN_001",
  "customer_known": true,
  "predicted_duration_min": 49.5,
  "duration_range_min": [45.1, 54.0],
  "predicted_end_time": "2025-01-14 13:49",
  "predicted_energy_kwh": 33.0,
  "energy_range_kwh": [29.2, 36.8],
  "estimated_cost": 21.15,
  "latency_ms": 7.45
}
```

| Request | Predicted duration (range) | Predicted end | Predicted energy (range) | Estimated cost |
|---|---|---|---|---|
| Known customer, 50 kW, Tuesday 13:00 | 49.5 min (45.1 to 54.0) | 13:49 | 33.0 kWh (29.2 to 36.8) | 21.15 |
| Known customer, 300 kW, Tuesday 13:05 | 19.5 min (17.0 to 21.9) | 13:24 | 75.5 kWh (67.4 to 80.2) | 48.34 |
| New customer, 150 kW, Saturday 22:30 | 24.5 min (22.0 to 26.9) | 22:54 | 48.8 kWh (43.1 to 54.8) | Not requested |

A customer with no history gets the training-period averages and is marked `customer_known: false`. An unknown charger ID is rejected with a 422 error and a clear message, and a missing field is rejected before the model runs. A prediction took about 6 milliseconds in the notebook test.

To run the service locally, copy the files from `output/` into one folder and run:

```
pip install fastapi uvicorn xgboost pandas
MODEL_DIR=. uvicorn api_app:app --reload
```

## Operational Use Cases

- **Choosing a charger and estimating a wait.** A 300 kW charger delivers 3.88 kWh per minute against 2.00 on 150 kW and 0.67 on 50 kW, and can serve 3.1 sessions an hour against 2.5 and 1.2. For a driver waiting for a charger to free up, the expected wait is 49.5, 24.5 and 19.5 minutes on 50 kW, 150 kW and 300 kW, and the predictions match the actual averages in the test period to within 0.1 minute.
- **Forecasting station energy.** If the number of sessions at a station is known in advance (for example from bookings), adding up the predicted energy gives the daily energy of a station to within 1.6% (median). 90% of the 6,072 station-days are within 4.1%, and for the whole network the median daily error is 0.32%. This does not forecast how many sessions will occur.
- **Flagging unusual sessions.** 1,501 of the 84,061 test sessions (1.79%) fall outside the 0.5th to 99.5th percentile of the model's errors for their charger type, about 1% on each measure by design. The flags are spread across chargers (the top five have 16 to 18 against an average of 7.5). A charger with many more flags than the others would be worth inspecting.

## Recommendations

**Prediction and deployment**
1. **Use the charger type for the first estimate.** A charger-type lookup is as accurate as the models. Keep XGBoost behind the API for consistency, but do not expect extra accuracy from adding more features.
2. **Show a range, not one number.** Show drivers the predicted end time with its 80% range: about 4.4 minutes either way on 50 kW chargers and 2.5 minutes on faster ones.
3. **Pilot the API at a few stations.** Compare predicted and actual end times for a month and track the share of sessions that land inside the range (it should stay near 80%).
4. **Use predicted energy for site planning only when sessions are known.** Daily station energy is accurate to about 2% given the number of sessions, so pair it with a demand forecast.

**Data and monitoring**
5. **Collect data that could explain the rest.** Vehicle model, battery level on arrival and charge limit are not in the data and may explain the remaining 2 to 3 kWh of error.
6. **Retrain and recalibrate regularly.** Re-fit the models and the ranges every few months, and re-check the range coverage (78.7% to 81.5% here) and the error (2.0 minutes and 3.2 kWh) on new sessions.
7. **Refresh the customer history table** before each deployment, because the API reads a stored snapshot of each customer's past sessions.

## Dashboard

Built in Power BI, three pages:
- **Model Accuracy**: KPI cards, a model comparison by target, the accuracy table, predicted against actual duration and energy, error by charger type and error by time of day
- **What Drives Sessions**: feature importance and gain share by target, the gaps for other features, duration and energy by charger type, actual against predicted averages and charger throughput
- **Ranges, API and Use Cases**: range coverage by charger type, the range limits, the API example table, the station energy forecast, flagged sessions by charger and the flagged session list

See `dashboard/` for the `.pbix` file and page screenshots.

## Reproducing This Project

1. Download the raw dataset from the Kaggle link above.
2. Run the notebook in `notebooks/` from top to bottom in a fresh session. Set `DATA_PATH` to the location of the dataset. It trains the models and writes the CSV files, model files, API files, `kpi_summary.json` and the `figures/` folder. It takes a few minutes, mostly to train the random forests.
3. Open the `.pbix` in `dashboard/` and refresh the data sources if the CSV paths have changed.
4. To try the API, follow the steps in the API section above.

## Tools Used

Python (pandas, NumPy, scikit-learn, XGBoost, joblib, Matplotlib, Seaborn) · FastAPI · Kaggle Notebooks · Power BI

## Limitations

- The dataset appears simulated. Duration and energy depend almost entirely on the charger type, and time, region, user type and customer have no effect, so real-world sessions may depend on much more (vehicle, battery level, charge limit and temperature).
- The models match a simple average, so the project shows that sessions are predictable from the charger type, not that machine learning adds accuracy. The accuracy is measured on one test period (July to December 2024).
- The prediction ranges assume that the spread of errors stays as it was from January to June 2024, and energy on 300 kW chargers is capped at 80 kWh in this data.
- The API is a mockup. It loads files from disk, reads a fixed snapshot of customer history and has no security, logging or monitoring.
- The station energy forecast assumes the number of sessions is known, and the unusual-session flags are, by construction, the tails of the error, so in this data they are random variation and not faults.
- Estimated cost uses the price per kWh given in the request, in the dataset's price units.
