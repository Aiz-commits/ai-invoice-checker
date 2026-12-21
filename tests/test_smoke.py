from invoice_robot import config


def test_config_rates():
    assert config.vat_rates(2026) == config.vat_rates(2030) == (20, 10, 0)
    assert config.vat_rates(2020) == (20, 14, 10, 7, 0)
    assert config.MAX_AGE_DAYS == 730
