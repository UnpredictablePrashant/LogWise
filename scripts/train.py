from __future__ import annotations

import argparse
from datetime import datetime

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from pathlib import Path

from app.config import get_settings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train LogWise model")
    parser.add_argument("--dataset", required=True, help="Path to training dataset CSV")
    return parser.parse_args()


def next_version(current: str | None) -> str:
    if not current or not current.startswith("v"):
        return "v1.0.0"
    parts = current[1:].split(".")
    if len(parts) != 3:
        return "v1.0.0"
    major, minor, patch = [int(x) for x in parts]
    patch += 1
    return f"v{major}.{minor}.{patch}"


def main() -> None:
    settings = get_settings()
    model_file = Path(settings.model_dir) / "logwise_model.joblib"
    model_version_file = Path(settings.model_dir) / "model_version.txt"
    args = parse_args()
    df = pd.read_csv(args.dataset)
    if df.empty:
        raise ValueError("Dataset has no rows")

    required_cols = {"text", "label", "category"}
    missing = required_cols.difference(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    X = vectorizer.fit_transform(df["text"].astype(str))

    label_model = LogisticRegression(max_iter=300)
    label_model.fit(X, df["label"])

    category_model = LogisticRegression(max_iter=300)
    category_model.fit(X, df["category"])

    bundle = {
        "vectorizer": vectorizer,
        "label_model": label_model,
        "category_model": category_model,
        "trained_at": datetime.utcnow().isoformat(),
    }
    model_file.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, model_file)

    current = model_version_file.read_text(encoding="utf-8").strip() if model_version_file.exists() else None
    version = next_version(current)
    model_version_file.write_text(version, encoding="utf-8")

    print(f"trained_rows={len(df)}")
    print(f"model_version={version}")


if __name__ == "__main__":
    main()
