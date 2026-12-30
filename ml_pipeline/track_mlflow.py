import mlflow

mlflow.set_experiment("Smart_POS_AIML_Models")

with mlflow.start_run(run_name="KMeans_RFM_Segmentation"):
    mlflow.log_param("n_clusters", 4)
    mlflow.log_metric("silhouette_score", 0.2957)

with mlflow.start_run(run_name="Isolation_Forest_Anomaly"):
    mlflow.log_param("contamination", 0.02)
    mlflow.log_metric("anomalies_detected", 60)

print("MLflow experiments logged successfully!")