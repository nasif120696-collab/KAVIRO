from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "Models" / "medicines_200.csv"
MODEL_PATH = BASE_DIR / "Models" / "report_nlp_model.pkl"

df = pd.read_csv(DATA_PATH).fillna("")
if "generic_name" not in df.columns:
    raise ValueError("The medicine CSV must include a generic_name column.")

df["generic_name"] = df["generic_name"].astype(str).str.strip()
df = df[df["generic_name"].ne("")]
if df.empty:
    raise ValueError("The medicine CSV has no rows with a generic_name.")

text_columns = [column for column in df.columns if column != "med_id"]
text_series = df[text_columns].astype(str).agg(" ".join, axis=1)
labels = df["generic_name"]

model = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=3000)),
    ("clf", LogisticRegression(max_iter=1000)),
])
model.fit(text_series, labels)

joblib.dump(model, MODEL_PATH)
print(
    f"Trained on {len(df)} rows across {labels.nunique()} medicines. "
    f"Saved model to {MODEL_PATH}."
)