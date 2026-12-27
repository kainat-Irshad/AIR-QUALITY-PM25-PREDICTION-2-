# Pakistan Air Quality PM2.5 Prediction

## 1. Project Overview

This project is an end-to-end machine learning system that analyzes air quality data and predicts next-hour PM2.5 concentrations for five Pakistani cities:

- Lahore
- Islamabad
- Rawalpindi
- Sialkot
- Karachi

The project combines data collection, preprocessing, exploratory data analysis, machine learning, model evaluation, and an interactive Streamlit dashboard.

## 2. Project Features

- Air quality data collection using the Open-Meteo API.
- Data cleaning and preprocessing.
- Exploratory Data Analysis (EDA).
- Chronological training and testing data split.
- Feature engineering.
- Machine learning model training and comparison.
- Hyperparameter tuning using GridSearchCV.
- Time-aware cross-validation.
- Model evaluation and prediction.
- Interactive Streamlit dashboard.
- FastAPI backend for prediction services.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Pandas | Data manipulation |
| NumPy | Numerical operations |
| Scikit-learn | Machine learning and preprocessing |
| Matplotlib / Plotly | Data visualization |
| Streamlit | Interactive dashboard |
| FastAPI | Backend API |
| Joblib | Saving and loading trained models |
| Open-Meteo API | Air quality data source |

## 4. Machine Learning Models

The project compares three regression algorithms:

1. Linear Regression
2. Random Forest Regressor
3. Gradient Boosting Regressor

GridSearchCV and time-aware cross-validation are used for hyperparameter tuning and model selection.

The target variable is `target_pm2_5_next_1h`, representing the next-hour PM2.5 concentration.

## 5. Dataset

The dataset contains approximately 190,339 observations and 20 columns.

It includes:
- Timestamp and city information.
- Geographic coordinates.
- Air quality pollutant measurements.
- Time-based features.
- Previous-hour pollutant values.
- Next-hour PM2.5 target.

## 6. Model Evaluation

The regression models are evaluated using:

- Mean Absolute Error (MAE)
- Root Mean Squared Error (RMSE)
- R² Score

A separate chronological test dataset is used to evaluate final model performance.

## 7. Project Structure

```text
AIR-QUALITY-PM25-PREDICTION-2-
│
├── backend/          # FastAPI backend
├── data/             # Dataset and processed data
├── frontend/         # React frontend
├── ml/               # ML preprocessing and pipeline
├── models/           # Saved trained models
├── reports/          # Evaluation reports and results
├── src/
│   ├── data/         # Data collection and transformation
│   └── models/       # Training and evaluation
├── tests/            # Project tests
│
├── app.py            # Streamlit dashboard
├── requirements.txt  # Python dependencies
├── pyproject.toml
└── README.md
```

## 8. Installation

Clone the repository:

```bash
git clone https://github.com/kainat-Irshad/AIR-QUALITY-PM25-PREDICTION-2-.git
```

Navigate into the project directory:

```bash
cd AIR-QUALITY-PM25-PREDICTION-2-
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 9. Running the Project

### Run the Streamlit Dashboard

```bash
streamlit run app.py
```

### Prepare the Training and Testing Data

```bash
python ml/train_test_split.py
```

### Check for Data Leakage

```bash
python -m src.models.check_leakage
```

### Train and Compare Models

```bash
python -m src.models.train
```

### Evaluate Models

```bash
python -m src.models.evaluate
```

## 10. Data Source

Air quality data is obtained from the Open-Meteo Air Quality API:

https://open-meteo.com/en/docs/air-quality-api

## 11. Project Objective

The main objective is to use historical air quality measurements and machine learning techniques to forecast next-hour PM2.5 concentrations and provide an interactive way to explore air quality across selected Pakistani cities.

## 12. Disclaimer

The predictions are machine learning estimates and should not be treated as official AQI measurements or medical advice.
