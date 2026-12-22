"""Read tickets from a JSON file."""
import json

from .models import Ticket


class TicketFileError(Exception):
    """A problem with the input file, described for the person running the tool."""


def _to_ticket(record: dict) -> Ticket:
    return Ticket(
        id=record["id"],
        customer_name=record["customer"]["name"],
        customer_email=record["customer"]["email"],
        subject=record["subject"],
        category=record["category"],
        priority=record["priority"],
        status=record["status"],
    )


def load_tickets(path: str) -> list[Ticket]:
    try:
        with open(path, encoding="utf-8") as handle:
            records = json.load(handle)
    except FileNotFoundError:
        raise TicketFileError(f"File not found: {path}") from None
    except json.JSONDecodeError as error:
        raise TicketFileError(f"Invalid JSON at line {error.lineno}: {error.msg}") from None
    except UnicodeDecodeError:
        raise TicketFileError(f"File is not UTF-8 text: {path}") from None
    except OSError as error:
        raise TicketFileError(f"Cannot read {path}: {error.strerror}") from None

    if not isinstance(records, list):
        raise TicketFileError("The file must contain a JSON list of tickets")

    tickets, seen = [], set()
    for number, record in enumerate(records, start=1):
        try:
            ticket = _to_ticket(record)
        except KeyError as error:
            raise TicketFileError(f"Ticket {number}: missing field {error}") from None
        except TypeError:
            raise TicketFileError(f"Ticket {number}: wrong data type") from None
        except ValueError as error:
            raise TicketFileError(f"Ticket {number}: {error}") from None
        if ticket.id in seen:
            raise TicketFileError(f"Ticket {number}: duplicate id {ticket.id}")
        seen.add(ticket.id)
        tickets.append(ticket)
    return tickets
