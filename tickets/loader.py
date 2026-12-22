"""Read tickets from a JSON file."""
import json

from .models import Ticket


def load_tickets(path: str) -> list[Ticket]:
    with open(path, encoding="utf-8") as handle:
        records = json.load(handle)
    return [
        Ticket(
            id=r["id"],
            customer_name=r["customer"]["name"],
            customer_email=r["customer"]["email"],
            subject=r["subject"],
            category=r["category"],
            priority=r["priority"],
            status=r["status"],
        )
        for r in records
    ]
