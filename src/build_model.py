from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier

from src.train_mlflow import load_data, split_data


def main():
    train, _ = split_data(load_data("data/flights_sample.csv"))
    model = RandomForestClassifier(n_estimators=80, max_depth=3, random_state=42)
    model.fit(train[["DepHour", "IsWeekend"]], train["target"])
    if model.classes_.tolist() != [0, 1]:
        raise ValueError("Both delay classes are required")
    Path("models").mkdir(exist_ok=True)
    joblib.dump(model, "models/model.joblib")


if __name__ == "__main__":
    main()
