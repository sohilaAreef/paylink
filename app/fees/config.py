"""Fee and commission rules. Business values live here, not in the code."""

FEE_CONFIG = {
    "fees": {
        "electroco": {"type": "fixed", "value": "2.50"},
        "aquaco": {"type": "fixed", "value": "2.50"},
        "topupnet": {"type": "percentage", "rate": "0.015", "minimum": "1.00"},
        "netco": {"type": "tiered", "threshold": "200", "low": "2.00", "high": "4.00"},
    },
    # Example: {"biller": "topupnet", "start": "2026-12-01", "end": "2026-12-31"}
    "promotion": None,
    "commission_rate": "0.40",
}

# Billers created by an admin reuse the rule of their service type.
SERVICE_DEFAULT_RULE = {
    "electricity": "electroco",
    "water": "aquaco",
    "mobile": "topupnet",
    "internet": "netco",
}
