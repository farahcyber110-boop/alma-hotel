"""Simulated payment. No card data, no network and no real money."""

# An administrator puts a demo account in this group to make its online payments fail (D6).
FAILURE_GROUP = "Simulate payment failure"
DECLINED = "simulated_decline"


def simulate(user):
    """Return "" for success, or the reason code of a controlled failure. Never random."""
    return DECLINED if user.groups.filter(name=FAILURE_GROUP).exists() else ""
