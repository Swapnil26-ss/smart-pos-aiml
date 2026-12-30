import os
import joblib
from mlxtend.frequent_patterns import fpgrowth, association_rules
from data_loader import load_basket_df

os.makedirs("ml_pipeline/saved_models", exist_ok=True)

def run_market_basket():
    print("1. Loading basket data from PostgreSQL...")
    df = load_basket_df()

    print("2. Creating Transaction x Product matrix...")
    basket = (
        df.groupby(["transaction_id", "product_name"])["quantity"]
        .sum()
        .unstack()
        .fillna(0)
    )
    basket_bool = basket.map(lambda x: x > 0)

    print("3. Running FP-Growth...")
    freq_items = fpgrowth(basket_bool, min_support=0.02, use_colnames=True)
    rules = association_rules(freq_items, metric="lift", min_threshold=1.0)
    rules = rules.sort_values("lift", ascending=False)

    print(f"\nTop 5 Product Recommendations (Total Rules: {len(rules)}):")
    print(rules[["antecedents", "consequents", "support", "confidence", "lift"]].head(5))

    joblib.dump(rules, "ml_pipeline/saved_models/market_basket_rules.pkl")
    print("\nMarket Basket rules saved!")

if __name__ == "__main__":
    run_market_basket()