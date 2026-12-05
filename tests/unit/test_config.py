"""
tests/unit/test_config.py – Tests for core/config.py (F6).
"""

from core.config import Config, load_config


def test_default_config_values():
    cfg = Config()
    assert cfg.step1 is True
    assert cfg.step2 is True
    assert cfg.step3 is True
    assert cfg.temperature == 0.0
    assert cfg.seed == 42


def test_load_config_missing_file_returns_defaults():
    cfg = load_config("/nonexistent/path/config.yaml")
    assert isinstance(cfg, Config)


def test_config_flags_can_be_disabled():
    cfg = Config(step1=False, step2=False, step3=False)
    assert cfg.step1 is False
    assert cfg.step2 is False
    assert cfg.step3 is False
