import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

df = pd.read_csv("Models/medicines_200.csv").fillna("")

# Combine all columns into rich training text for each medicine
text_series = df.astype(str).agg(" ".join, axis=1)

# Auto-select the category/label column (or medicine name if every row is unique)
target_col = df.columns[-1]
y = df[target_col].astype(str) if df[target_col].nunique() < len(df) // 2 else df.iloc[:, 0].astype(str)

model = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=3000)),
    ("clf", LogisticRegression(max_iter=1000)),
])
model.fit(text_series, y)

joblib.dump(model, "Models/report_nlp_model.pkl")
print(f"Trained successfully on {len(df)} medicines! Columns found: {list(df.columns)}")