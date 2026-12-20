"""MLflow pyfunc that returns the positive-class probability for a 15-column frame."""
from __future__ import annotations

import numpy as np
import mlflow.pyfunc


class NERiskPyfunc(mlflow.pyfunc.PythonModel):
    def __init__(self, pipeline):
        self.pipeline = pipeline

    def predict(self, context, model_input, params=None):  # noqa: ARG002
        proba = self.pipeline.predict_proba(model_input)
        return np.asarray(proba)[:, 1].astype(float)
