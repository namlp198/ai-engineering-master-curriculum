"""Pipeline CHO SẴN có lỗi. Đừng sửa file này: viết clean_pipeline.py."""

import numpy as np
from sim_logs import FEATURES
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


def evaluate(data):
    names = [*FEATURES, "session_id"]
    X = np.column_stack([data[n] for n in names])
    y = data["label"]
    X = StandardScaler().fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(X, y, random_state=0)
    model = LogisticRegression(max_iter=1000).fit(X_train, y_train)
    return average_precision_score(y_test, model.predict_proba(X_test)[:, 1])
