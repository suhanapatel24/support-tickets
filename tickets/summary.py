"""Count tickets. A plain function is enough: there is no state to protect."""
from collections import Counter

from .models import Ticket


def summarize(tickets: list[Ticket]) -> dict:
    return {
        "total": len(tickets),
        "status": dict(Counter(t.status for t in tickets)),
        "category": dict(Counter(t.category for t in tickets)),
        "priority": dict(Counter(t.priority for t in tickets)),
    }
