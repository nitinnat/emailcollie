from datetime import date

from api.routers.expenses import _recurring_monthly


def _tx(merchant, amount, day, period="monthly", **extra):
    return {"merchant_normalized": merchant, "amount": amount, "date": day, "is_recurring": True,
            "recurrence_period": period, "currency": "USD", **extra}


def test_recurring_monthly_uses_latest_charge_per_merchant():
    txns = [_tx("Streamer", 10.0, f"2026-{m:02d}-05") for m in range(1, 12)]
    txns.append(_tx("Streamer", 12.0, "2026-12-05"))
    assert _recurring_monthly(txns, date(2026, 12, 16)) == {"USD": 12.0}


def test_recurring_monthly_normalizes_periods():
    txns = [
        _tx("Annual", 120.0, "2026-06-01", "annual"),
        _tx("Weekly", 10.0, "2026-12-14", "weekly"),
        _tx("OneOff", 50.0, "2026-12-01", is_recurring=False),
    ]
    assert _recurring_monthly(txns, date(2026, 12, 16)) == {"USD": round(10 + 10 * 30.44 / 7, 2)}


def test_recurring_monthly_drops_lapsed_subscriptions():
    txns = [_tx("Cancelled", 15.0, "2026-08-01"), _tx("Active", 5.0, "2026-12-01")]
    assert _recurring_monthly(txns, date(2026, 12, 16)) == {"USD": 5.0}
