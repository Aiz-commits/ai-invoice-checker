from invoice_robot import config


def test_config_rates():
    assert config.VAT_RATES == (20, 14, 10, 7, 0)
    assert config.MAX_AGE_DAYS == 730
