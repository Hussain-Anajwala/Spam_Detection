from __future__ import annotations

import os
import argparse
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
import joblib

from ..utils.preprocess import preprocess_email_text


def find_default_dataset() -> str | None:
    # Prefer Project/data/enron_dataset.csv if present, else use attached Google_Colab/enron_spam_data.csv
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    data_candidates = [
        os.path.join(project_root, "data", "enron_dataset.csv"),
        os.path.join(project_root, "..", "Google_Colab", "enron_spam_data.csv"),
    ]
    for path in data_candidates:
        if os.path.exists(path):
            return os.path.abspath(path)
    return None


def load_dataset(csv_path: str) -> pd.DataFrame:
    # Robust CSV read with encoding fallback
    try:
        df = pd.read_csv(csv_path)
    except UnicodeDecodeError:
        df = pd.read_csv(csv_path, encoding="latin-1")
    # Expect either columns: ['text', 'label'] or ['message', 'label'] or enron style columns
    text_col = None
    text_candidates = [
        "text",
        "message",
        "Message",
        "email",
        "Email",
        "content",
        "EmailText",
        "MessageBody",
        "Body",
        "body",
        "Email Content",
    ]
    for candidate in text_candidates:
        if candidate in df.columns:
            text_col = candidate
            break
    if text_col is None:
        # Try common enron columns 'Message' or combined 'Subject' + 'Message'
        if {"Subject", "Message"}.issubset(df.columns):
            df["text"] = (df["Subject"].fillna("") + " " + df["Message"].fillna("")).astype(str)
            text_col = "text"
        else:
            raise ValueError(f"Could not find a text/message column in dataset. Available columns: {list(df.columns)}")

    label_col = None
    label_candidates = [
        "label",
        "Label",
        "is_spam",
        "spam",
        "Spam",
        "Spam/Ham",
        "target",
        "Target",
        "category",
        "Category",
        "class",
        "Class",
        "labels",
    ]
    for candidate in label_candidates:
        if candidate in df.columns:
            label_col = candidate
            break
    if label_col is None:
        raise ValueError(f"Could not find a label column in dataset (expected spam/ham labels). Available columns: {list(df.columns)}")

    # Normalize labels to 0/1 where 1=spam
    labels = df[label_col]
    if labels.dtype == object:
        labels = (
            labels.astype(str)
            .str.strip()
            .str.lower()
            .map({"spam": 1, "ham": 0, "1": 1, "0": 0, "true": 1, "false": 0})
        )
    labels = labels.fillna(0).astype(int)

    texts = df[text_col].astype(str).fillna("")
    texts = texts.apply(preprocess_email_text)

    return pd.DataFrame({"text": texts, "label": labels})


def train_and_save(csv_path: str, out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    df = load_dataset(csv_path)
    # Stratified split when possible; fallback if class counts are too small
    try:
        X_train, X_test, y_train, y_test = train_test_split(
            df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
        )
    except ValueError:
        X_train, X_test, y_train, y_test = train_test_split(
            df["text"], df["label"], test_size=0.2, random_state=42
        )

    vectorizer = TfidfVectorizer(max_features=20000, ngram_range=(1, 2), min_df=2)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    model = LogisticRegression(max_iter=200)
    model.fit(X_train_vec, y_train)

    y_pred = model.predict(X_test_vec)
    report = classification_report(y_test, y_pred, output_dict=True)

    joblib.dump(model, os.path.join(out_dir, "model.pkl"))
    joblib.dump(vectorizer, os.path.join(out_dir, "vectorizer.pkl"))

    return {
        "f1_spam": report["1"]["f1-score"],
        "f1_ham": report["0"]["f1-score"],
        "accuracy": report["accuracy"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train spam classifier and save artifacts")
    parser.add_argument("--csv", type=str, default=None, help="Path to dataset CSV")
    parser.add_argument("--out", type=str, default=None, help="Output directory (defaults to backend/)")
    args = parser.parse_args()

    csv_path = args.csv or find_default_dataset()
    if not csv_path or not os.path.exists(csv_path):
        raise SystemExit("Dataset CSV not found. Provide --csv path or place file in data/ or Google_Colab/")

    backend_dir = os.path.dirname(os.path.dirname(__file__))
    out_dir = args.out or backend_dir

    metrics = train_and_save(csv_path, out_dir)
    print({"csv": csv_path, "out": out_dir, **metrics})


if __name__ == "__main__":
    main()


