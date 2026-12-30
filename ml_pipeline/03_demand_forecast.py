import os
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_squared_error
from sklearn.preprocessing import MinMaxScaler
from xgboost import XGBRegressor
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense
from data_loader import load_daily_sales_df

os.makedirs("ml_pipeline/saved_models", exist_ok=True)

def run_demand_forecast():
    print("1. Loading daily sales from PostgreSQL...")
    df = load_daily_sales_df()
    df["sale_date"] = pd.to_datetime(df["sale_date"])
    df = df.set_index("sale_date").asfreq("D").fillna(0).reset_index()

    # --- Part A: XGBoost ---
    df["lag_1"] = df["daily_revenue"].shift(1)
    df["lag_7"] = df["daily_revenue"].shift(7)
    df["day_of_week"] = df["sale_date"].dt.dayofweek
    xgb_df = df.dropna().copy()

    X = xgb_df[["lag_1", "lag_7", "day_of_week"]]
    y = xgb_df["daily_revenue"]
    split = int(len(xgb_df) * 0.8)

    xgb_model = XGBRegressor(n_estimators=100, learning_rate=0.05, random_state=42)
    xgb_model.fit(X[:split], y[:split])
    xgb_preds = xgb_model.predict(X[split:])
    xgb_rmse = np.sqrt(mean_squared_error(y[split:], xgb_preds))
    print(f"2. XGBoost RMSE: {xgb_rmse:.2f}")
    joblib.dump(xgb_model, "ml_pipeline/saved_models/xgboost_demand.pkl")

    # --- Part B: LSTM ---
    scaler = MinMaxScaler()
    scaled_rev = scaler.fit_transform(df[["daily_revenue"]])

    seq_len = 14
    X_seq, y_seq = [], []
    for i in range(seq_len, len(scaled_rev)):
        X_seq.append(scaled_rev[i - seq_len : i, 0])
        y_seq.append(scaled_rev[i, 0])
    X_seq, y_seq = np.array(X_seq), np.array(y_seq)
    X_seq = X_seq.reshape((X_seq.shape[0], X_seq.shape[1], 1))

    split_l = int(len(X_seq) * 0.8)
    lstm_model = Sequential([
        LSTM(32, activation="relu", input_shape=(seq_len, 1)),
        Dense(1),
    ])
    lstm_model.compile(optimizer="adam", loss="mse")
    print("3. Training LSTM (15 epochs)...")
    lstm_model.fit(X_seq[:split_l], y_seq[:split_l], epochs=15, batch_size=16, verbose=0)

    lstm_preds = scaler.inverse_transform(lstm_model.predict(X_seq[split_l:], verbose=0))
    y_true = scaler.inverse_transform(y_seq[split_l:].reshape(-1, 1))
    lstm_rmse = np.sqrt(mean_squared_error(y_true, lstm_preds))
    print(f"4. LSTM RMSE: {lstm_rmse:.2f}")

    lstm_model.save("ml_pipeline/saved_models/lstm_demand.h5")
    joblib.dump(scaler, "ml_pipeline/saved_models/lstm_scaler.pkl")
    print("\nBoth Demand Forecasting models saved!")

if __name__ == "__main__":
    run_demand_forecast()