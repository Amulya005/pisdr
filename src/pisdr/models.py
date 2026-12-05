"""Models. Advanced models are always compared against meaningful baselines:
a majority-class rule, logistic regression, and a random forest. LightGBM is
used when installed; otherwise sklearn's HistGradientBoosting is the fallback
so results never depend on an optional dependency being present."""
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def get_models(seed=42):
    models = {
        "logistic": make_pipeline(StandardScaler(),
                                  LogisticRegression(max_iter=1000)),
        "random_forest": RandomForestClassifier(n_estimators=300, random_state=seed,
                                                n_jobs=-1),
    }
    try:
        from lightgbm import LGBMClassifier
        models["lightgbm"] = LGBMClassifier(random_state=seed, verbose=-1)
    except ImportError:
        models["gradient_boosting"] = HistGradientBoostingClassifier(random_state=seed)
    return models


def build_dataco_model(seed=42, max_iter=300):
    """The canonical DataCo model: the shared preprocessor (features.py)
    plus HistGradientBoosting, as one sklearn Pipeline so preprocessing is
    fitted on training data only and travels with the model artifact.

    Every DataCo script previously rebuilt this pipeline inline with
    hardcoded parameters; they now call this builder with values taken
    from the validated config (pisdr.config.load_config).
    """
    from sklearn.pipeline import Pipeline
    from .features import dataco_preprocessor
    return Pipeline([
        ("prep", dataco_preprocessor()),
        ("gb", HistGradientBoostingClassifier(max_iter=max_iter,
                                              random_state=seed)),
    ])
