"""Configuration loading for PISDR. All experiment parameters live in YAML
configs so every reported number traces to a config file (see docs/03).

`load_config` is the ONLY supported way to read configuration: it merges
the file over DEFAULTS, validates types and ranges, and raises ConfigError
with a specific message on any problem. Before the final-hardening pass the
loader existed but no script called it and parameters were hardcoded across
eight scripts; that is the inconsistency this module now prevents.
"""
from pathlib import Path
import yaml

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "configs" / "config.yaml"


class ConfigError(ValueError):
    """Raised when a configuration file is missing, malformed or invalid."""


# Defaults mirror configs/config.yaml. A config file may omit keys; the
# defaults below then apply. Unknown keys are rejected so typos cannot
# silently no-op.
DEFAULTS = {
    "experiment": {"seed": 42, "test_frac": 0.25, "cal_frac": 0.20,
                   "rolling_splits": 3},
    "model": {"name": "hist_gradient_boosting", "max_iter": 300,
              "threshold": 0.5, "conformal_alpha": 0.10,
              "mondrian_min_cal_size": 50},
    "training": {"artifact_dir": "models", "model_filename": "model.joblib",
                 "metadata_filename": "metadata.json", "schema_version": 1},
    "simulator": {"daily_demand": 25.0, "safety_stock": 120.0, "delay_days": 6,
                  "expedite_cost": 180.0, "stockout_cost_per_unit_day": 4.0,
                  "expedite_effectiveness": 1.0},
    "policies": {"rule_min_days": 7},
    "data": {"dataco_path": "data/raw/DataCoSupplyChainDataset.csv"},
}


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _validate(cfg):
    exp, mdl, sim = cfg["experiment"], cfg["model"], cfg["simulator"]
    checks = [
        (isinstance(exp["seed"], int), "experiment.seed must be an int"),
        (0 < exp["test_frac"] < 1, "experiment.test_frac must be in (0, 1)"),
        (0 < exp["cal_frac"] < 1, "experiment.cal_frac must be in (0, 1)"),
        (isinstance(exp["rolling_splits"], int) and exp["rolling_splits"] >= 1,
         "experiment.rolling_splits must be a positive int"),
        (isinstance(mdl["max_iter"], int) and mdl["max_iter"] >= 1,
         "model.max_iter must be a positive int"),
        (0 <= mdl["threshold"] <= 1, "model.threshold must be in [0, 1]"),
        (0 < mdl["conformal_alpha"] < 1,
         "model.conformal_alpha must be in (0, 1)"),
        (isinstance(mdl["mondrian_min_cal_size"], int)
         and not isinstance(mdl["mondrian_min_cal_size"], bool)
         and mdl["mondrian_min_cal_size"] >= 1,
         "model.mondrian_min_cal_size must be a positive int"),
        (isinstance(cfg["training"]["schema_version"], int)
         and cfg["training"]["schema_version"] >= 1,
         "training.schema_version must be a positive int"),
    ]
    for key in ("daily_demand", "safety_stock", "expedite_cost",
                "stockout_cost_per_unit_day"):
        checks.append((_is_number(sim[key]) and sim[key] >= 0,
                       f"simulator.{key} must be a non-negative number"))
    checks.append((isinstance(sim["delay_days"], int) and sim["delay_days"] >= 1,
                   "simulator.delay_days must be a positive int"))
    checks.append((0 < sim["expedite_effectiveness"] <= 1,
                   "simulator.expedite_effectiveness must be in (0, 1]"))
    checks.append((isinstance(cfg["policies"]["rule_min_days"], int)
                   and cfg["policies"]["rule_min_days"] >= 0,
                   "policies.rule_min_days must be a non-negative int"))
    for ok, msg in checks:
        if not ok:
            raise ConfigError(msg)


def load_config(path=None, overrides=None):
    """Load, merge, and validate configuration.

    path: YAML file (defaults to configs/config.yaml). overrides: optional
    nested dict applied last, e.g. {"model": {"conformal_alpha": 0.05}} -
    the supported way for a caller to change behavior explicitly.
    """
    path = Path(path) if path else DEFAULT_CONFIG
    if not path.exists():
        raise ConfigError(f"config file not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    if not isinstance(raw, dict):
        raise ConfigError("config root must be a mapping")
    cfg = {section: dict(values) for section, values in DEFAULTS.items()}
    for source in (raw, overrides or {}):
        for section, values in source.items():
            if section not in DEFAULTS:
                raise ConfigError(f"unknown config section: {section!r}")
            if not isinstance(values, dict):
                raise ConfigError(f"config section {section!r} must be a mapping")
            for key, value in values.items():
                if key not in DEFAULTS[section]:
                    raise ConfigError(f"unknown config key: {section}.{key}")
                cfg[section][key] = value
    _validate(cfg)
    return cfg
