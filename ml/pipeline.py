
from sklearn.pipeline import Pipeline

from ml.preprocessing import build_preprocessor


def build_model_pipeline(X, model):
    """
    Combine preprocessing and a machine learning model.

    Parameters:
        X: Training feature DataFrame.
        model: Scikit-learn estimator.

    Returns:
        Complete Scikit-learn Pipeline.
    """

    # Create preprocessing component
    preprocessor = build_preprocessor(X)

    # Combine preprocessing and model
    pipeline = Pipeline(
        steps=[
            ("preprocessing", preprocessor),
            ("model", model)
        ]
    )

    return pipeline
