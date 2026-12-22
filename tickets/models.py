"""The ticket record and the rules that keep it valid."""
from dataclasses import dataclass

CATEGORIES = ("account", "billing", "bug", "shipping", "other")
PRIORITIES = ("low", "medium", "high")
STATUSES = ("open", "pending", "closed")


@dataclass(frozen=True)
class Ticket:
    """A class, not a dict: it can never exist in an invalid state."""

    id: int
    customer_name: str
    customer_email: str
    subject: str
    category: str
    priority: str
    status: str

    def __post_init__(self) -> None:
        if type(self.id) is not int or not 1 <= self.id <= 2**63 - 1:
            raise ValueError("id must be a positive whole number")
        for field in ("customer_name", "customer_email", "subject"):
            value = getattr(self, field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be non-empty text")
        for field, allowed in (
            ("category", CATEGORIES),
            ("priority", PRIORITIES),
            ("status", STATUSES),
        ):
            if getattr(self, field) not in allowed:
                raise ValueError(f"{field} must be one of {', '.join(allowed)}")
