from decimal import Decimal


MEMBERSHIP_RULES = {
    "STUDENT": {"max_books": 5, "loan_days": 14},
    "FACULTY": {"max_books": 10, "loan_days": 30},
    "GENERAL_PUBLIC": {"max_books": 3, "loan_days": 7},
}

# Fine per day, in INR, by tier and membership category. Use Decimal, never float.
FINE_TIERS = {
    "STUDENT": {"tier1": Decimal("2"), "tier2": Decimal("5"), "tier3": Decimal("10")},
    "FACULTY": {"tier1": Decimal("1"), "tier2": Decimal("3"), "tier3": Decimal("5")},
    "GENERAL_PUBLIC": {"tier1": Decimal("5"), "tier2": Decimal("10"), "tier3": Decimal("20")},
}
# tier1 = days 1-3 late, tier2 = days 4-7 late, tier3 = day 8+ late (per day, applied to each day within that tier)

GRACE_PERIOD_HOURS = 24
FINE_LIMIT_BEFORE_BLOCKED = Decimal("100")
STRIKES_BEFORE_SUSPENSION = 3
STRIKE_THRESHOLD_DAYS_LATE = 7
LIBRARY_TIMEZONE = "Asia/Kolkata"
