"""Config tests: the config file is authoritative - it loads with
defaults, accepts explicit overrides, and rejects bad values loudly."""
import pytest
import yaml

from pisdr.config import ConfigError, load_config


def test_default_config_loads_and_validates():
    cfg = load_config()
    assert cfg["experiment"]["seed"] == 42
    assert cfg["model"]["conformal_alpha"] == 0.10
    assert cfg["simulator"]["expedite_effectiveness"] == 1.0
    assert cfg["training"]["schema_version"] >= 1


def test_override_changes_effective_value():
    cfg = load_config(overrides={"model": {"conformal_alpha": 0.05}})
    assert cfg["model"]["conformal_alpha"] == 0.05


def test_unknown_key_rejected(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump({"model": {"conformal_alfa": 0.1}}))
    with pytest.raises(ConfigError):
        load_config(p)


def test_unknown_section_rejected(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump({"modle": {}}))
    with pytest.raises(ConfigError):
        load_config(p)


def test_invalid_alpha_rejected(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump({"model": {"conformal_alpha": 1.5}}))
    with pytest.raises(ConfigError):
        load_config(p)


def test_invalid_effectiveness_rejected(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump({"simulator": {"expedite_effectiveness": 0}}))
    with pytest.raises(ConfigError):
        load_config(p)


def test_missing_file_rejected(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "does-not-exist.yaml")


def test_partial_file_falls_back_to_defaults(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text(yaml.safe_dump({"experiment": {"seed": 7}}))
    cfg = load_config(p)
    assert cfg["experiment"]["seed"] == 7
    assert cfg["model"]["max_iter"] == 300  # default preserved
