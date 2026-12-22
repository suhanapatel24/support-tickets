"""Request and response shapes."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Category = Literal["account", "billing", "bug", "shipping", "other"]
Priority = Literal["low", "medium", "high"]
Status = Literal["open", "pending", "closed"]


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    customer_name: str = Field(min_length=1, max_length=100)
    customer_email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    subject: str = Field(min_length=1, max_length=200)
    category: Category = "other"
    priority: Priority = "medium"


class TicketUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category | None = None
    priority: Priority | None = None
    status: Status | None = None

    @model_validator(mode="after")
    def require_real_changes(self):
        if not self.model_fields_set:
            raise ValueError("send at least one field to change")
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("fields cannot be null")
        return self


class TicketOut(BaseModel):
    id: int
    customer_name: str
    customer_email: str
    subject: str
    category: Category
    priority: Priority
    status: Status
