from datetime import datetime

REQUIRED_FIELDS = {
    "customer_name",
    "tenant_name",
    "food_name",
    "quantity",
    "unit_price",
    "pickup_time"
}

VALID_STATUSES = {
    "PENDING",
    "PROCESSING",
    "READY",
    "COMPLETED",
    "CANCELLED"
}

STATUS_TRANSITIONS = {
    "PENDING": {"PROCESSING", "CANCELLED"},
    "PROCESSING": {"READY"},
    "READY": {"COMPLETED"},
    "COMPLETED": set(),
    "CANCELLED": set()
}

UPDATABLE_FIELDS = {"status"}

TEXT_FIELDS = {
    "customer_name",
    "tenant_name",
    "food_name"
}

MAX_TEXT_LENGTH = 100
DEFAULT_PAGE_LIMIT = 20
MAX_PAGE_LIMIT = 100
MAX_BODY_SIZE = 16 * 1024
MAX_QUANTITY = 50
MAX_UNIT_PRICE = 1_000_000

def validate_order(data: dict, partial: bool = False) -> None:
    """Memvalidasi data untuk pembuatan dan pembaruan pesanan."""

    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object")

    allowed_fields = (
        UPDATABLE_FIELDS if partial else REQUIRED_FIELDS
    )

    unknown_fields = set(data) - allowed_fields

    if unknown_fields:
        raise ValueError(
            f"Unknown fields: {', '.join(sorted(unknown_fields))}"
        )

    if partial:
        if not data:
            raise ValueError("Update data cannot be empty")
    else:
        missing_fields = REQUIRED_FIELDS - set(data)

        if missing_fields:
            raise ValueError(
                f"Missing required fields: "
                f"{', '.join(sorted(missing_fields))}"
            )

    for field in TEXT_FIELDS:
        if field in data:
            validate_text(field, data[field])

    for field in ("quantity", "unit_price"):
        if field in data:
            validate_positive_integer(field, data[field])

    if "pickup_time" in data:
        validate_pickup_time(data["pickup_time"])

    if "status" in data:
        validate_status(data["status"])


def validate_text(field: str, value) -> None:
    """Memastikan teks tidak kosong dan tidak terlalu panjang."""

    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")

    if len(value.strip()) > MAX_TEXT_LENGTH:
        raise ValueError(
            f"{field} cannot exceed {MAX_TEXT_LENGTH} characters"
        )


def validate_positive_integer(field: str, value) -> None:
    """Memvalidasi bilangan bulat positif dan batas nilai."""

    if type(value) is not int or value <= 0:
        raise ValueError(
            f"{field} must be a positive integer"
        )

    limits = {
        "quantity": MAX_QUANTITY,
        "unit_price": MAX_UNIT_PRICE
    }

    max_value = limits.get(field)

    if max_value is not None and value > max_value:
        raise ValueError(
            f"{field} cannot exceed {max_value}"
        )

def validate_pickup_time(value) -> None:
    """Memastikan waktu menggunakan ISO 8601 dan timezone."""

    if not isinstance(value, str) or "T" not in value:
        raise ValueError("pickup_time must use ISO 8601 format")

    try:
        pickup_time = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(
            "pickup_time must use ISO 8601 format"
        ) from None

    if pickup_time.utcoffset() is None:
        raise ValueError("pickup_time must include a timezone")


def validate_status(value) -> None:
    """Memastikan status termasuk dalam daftar yang diizinkan."""

    if not isinstance(value, str) or value not in VALID_STATUSES:
        raise ValueError(
            f"Invalid status. Allowed values: "
            f"{', '.join(sorted(VALID_STATUSES))}"
        )

def validate_status_transition(
    current_status: str,
    new_status: str
) -> None:
    """Memvalidasi perubahan status pesanan."""

    validate_status(current_status)
    validate_status(new_status)

    if current_status == new_status:
        return

    if new_status not in STATUS_TRANSITIONS[current_status]:
        raise ValueError(
            f"Cannot change status from "
            f"{current_status} to {new_status}"
        )

def validate_pagination(limit, cursor=None) -> tuple[int, str | None]:
    """Memvalidasi parameter pagination."""

    if type(limit) is int:
        page_limit = limit

    elif isinstance(limit, str) and limit.isascii() and limit.isdigit():
        try:
            page_limit = int(limit)
        except ValueError:
            raise ValueError("limit must be an integer") from None

    else:
        raise ValueError("limit must be an integer")

    if not 1 <= page_limit <= MAX_PAGE_LIMIT:
        raise ValueError(
            f"limit must be between 1 and {MAX_PAGE_LIMIT}"
        )

    if cursor is not None:
        if not isinstance(cursor, str) or not cursor.strip():
            raise ValueError("cursor must be a non-empty string")

    return page_limit, cursor