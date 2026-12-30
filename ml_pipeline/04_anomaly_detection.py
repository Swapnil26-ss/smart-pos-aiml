import os
import joblib
from sklearn.ensemble import IsolationForest
from sqlalchemy import text
from data_loader import get_engine, load_transactions_df

os.makedirs("ml_pipeline/saved_models", exist_ok=True)

def run_anomaly_detection():
    print("1. Loading transactions from PostgreSQL...")
    df = load_transactions_df()

    features = df[["total_amount", "discount_amount"]].fillna(0)

    print("2. Training Isolation Forest (contamination=0.02)...")
    iso_forest = IsolationForest(contamination=0.02, random_state=42)
    df["anomaly"] = iso_forest.fit_predict(features)
    df["anomaly_score"] = iso_forest.decision_function(features)

    anomalies = df[df["anomaly"] == -1]
    print(f"3. Detected {len(anomalies)} anomalous transactions out of {len(df)}!")

    joblib.dump(iso_forest, "ml_pipeline/saved_models/isolation_forest.pkl")

    print("4. Saving anomaly alerts to PostgreSQL (anomaly_logs)...")
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM anomaly_logs"))
        for _, row in anomalies.iterrows():
            conn.execute(
                text("""
                    INSERT INTO anomaly_logs (transaction_id, anomaly_score, reason)
                    VALUES (:tid, :score, :reason)
                """),
                {
                    "tid": int(row["transaction_id"]),
                    "score": float(row["anomaly_score"]),
                    "reason": f"Unusual bill amount: ₹{row['total_amount']:.2f}",
                },
            )
    print("Anomaly Detection completed and logged!")

if __name__ == "__main__":
    run_anomaly_detection()
    