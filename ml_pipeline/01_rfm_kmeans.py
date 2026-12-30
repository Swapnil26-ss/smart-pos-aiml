import os
import joblib
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from sqlalchemy import text
from data_loader import get_engine, load_transactions_df

os.makedirs("ml_pipeline/saved_models", exist_ok=True)

def run_rfm_segmentation():
    print("1. Loading transactions from PostgreSQL...")
    df = load_transactions_df()
    df["transaction_date"] = pd.to_datetime(df["transaction_date"])

    # Reference date = 1 day after latest transaction
    ref_date = df["transaction_date"].max() + pd.Timedelta(days=1)

    print("2. Calculating RFM (Recency, Frequency, Monetary)...")
    rfm = df.groupby("customer_id").agg(
        Recency=("transaction_date", lambda x: (ref_date - x.max()).days),
        Frequency=("transaction_id", "count"),
        Monetary=("total_amount", "sum"),
    ).reset_index()

    # Scale features for K-Means
    scaler = StandardScaler()
    rfm_scaled = scaler.fit_transform(rfm[["Recency", "Frequency", "Monetary"]])

    print("3. Training K-Means Clustering (K=4)...")
    kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
    rfm["Cluster"] = kmeans.fit_predict(rfm_scaled)

    score = silhouette_score(rfm_scaled, rfm["Cluster"])
    print(f"   Silhouette Score: {score:.4f}")

    # Map clusters to meaningful business segments based on average Monetary value
    cluster_order = rfm.groupby("Cluster")["Monetary"].mean().sort_values().index.tolist()
    segment_names = {
        cluster_order[0]: "At-Risk Customer",
        cluster_order[1]: "New / Occasional",
        cluster_order[2]: "Loyal Customer",
        cluster_order[3]: "Big Spender",
    }
    rfm["Segment"] = rfm["Cluster"].map(segment_names)

    print("\nSegment Distribution:")
    print(rfm["Segment"].value_counts())

    # Save model & scaler
    joblib.dump({"kmeans": kmeans, "scaler": scaler, "segment_names": segment_names}, "ml_pipeline/saved_models/kmeans_rfm.pkl")
    print("\n4. Updating customer segments in PostgreSQL...")
    engine = get_engine()
    with engine.begin() as conn:
        for _, row in rfm.iterrows():
            conn.execute(
                text("UPDATE customers SET rfm_segment = :seg WHERE customer_id = :cid"),
                {"seg": row["Segment"], "cid": int(row["customer_id"])},
            )

    print("RFM Customer Segmentation completed and saved to PostgreSQL!")

if __name__ == "__main__":
    run_rfm_segmentation()
