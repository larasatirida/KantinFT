import json
import uuid
from datetime import datetime, timezone

from botocore.exceptions import ClientError

from .database import (
    ORDERS_PREFIX,
    get_bucket_name,
    get_s3_client,
    get_order_key
)

from .validators import (
    TEXT_FIELDS,
    DEFAULT_PAGE_LIMIT,
    validate_order,
    validate_status_transition,
    validate_pagination
)

class OrderNotFoundError(Exception):
    """Pesanan tidak ditemukan."""
    pass

class OrderConflictError(Exception):
    """Pesanan berubah akibat request lain."""
    pass

def get_timestamp() -> str:
    """Menghasilkan timestamp UTC."""
    return datetime.now(timezone.utc).isoformat()


def normalize_data(data: dict) -> dict:
    """Membersihkan spasi pada field teks."""
    return {
        key: value.strip() if key in TEXT_FIELDS else value
        for key, value in data.items()
    }

def save_order(
    order: dict,
    etag: str | None = None
) -> None:
    """Menyimpan pesanan dengan conditional write."""

    s3 = get_s3_client()

    params = {
        "Bucket": get_bucket_name(),
        "Key": get_order_key(order["order_id"]),
        "Body": json.dumps(
            order,
            ensure_ascii=False
        ).encode("utf-8"),
        "ContentType": "application/json"
    }

    if etag is not None:
        params["IfMatch"] = etag
    else:
        params["IfNoneMatch"] = "*"

    try:
        s3.put_object(**params)

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if error_code in {
            "PreconditionFailed",
            "ConditionalRequestConflict",
            "412",
            "409"
        }:
            raise OrderConflictError(
                "Order has changed. Please refresh and try again"
            ) from error

        raise

def create_order(data: dict) -> dict:
    """Membuat pesanan baru."""
    validate_order(data)

    data = normalize_data(data)
    now = get_timestamp()

    order = {
        "order_id": str(uuid.uuid4()),
        **data,
        "total_price": data["quantity"] * data["unit_price"],
        "status": "PENDING",
        "created_at": now,
        "updated_at": now
    }

    save_order(order)

    return order

def get_order_with_etag(
    order_id: str
) -> tuple[dict, str]:
    """Mengambil data pesanan beserta ETag."""

    s3 = get_s3_client()

    try:
        result = s3.get_object(
            Bucket=get_bucket_name(),
            Key=get_order_key(order_id)
        )

        with result["Body"] as body:
            order = json.loads(body.read())

        return order, result["ETag"]

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if error_code in {
            "NoSuchKey",
            "404",
            "NotFound"
        }:
            raise OrderNotFoundError(
                f"Order {order_id} not found"
            ) from error

        raise

def get_order(order_id: str) -> dict:
    """Mengambil detail pesanan berdasarkan ID."""

    order, _ = get_order_with_etag(order_id)

    return order

def get_orders(
    limit: int = DEFAULT_PAGE_LIMIT,
    cursor: str | None = None
) -> dict:
    """Mengambil daftar pesanan menggunakan cursor pagination."""

    limit, cursor = validate_pagination(limit, cursor)

    s3 = get_s3_client()
    bucket_name = get_bucket_name()

    params = {
        "Bucket": bucket_name,
        "Prefix": ORDERS_PREFIX,
        "MaxKeys": limit
    }

    if cursor is not None:
        params["ContinuationToken"] = cursor

    try:
        result = s3.list_objects_v2(**params)

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if cursor is not None and error_code in {
            "InvalidArgument",
            "InvalidToken"
        }:
            raise ValueError(
                "Invalid pagination cursor"
            ) from error

        raise

    orders = []

    for item in result.get("Contents", []):
        key = item["Key"]

        if not key.endswith(".json"):
            continue

        try:
            response = s3.get_object(
                Bucket=bucket_name,
                Key=key
            )

            with response["Body"] as body:
                orders.append(json.loads(body.read()))

        except ClientError as error:
            error_code = error.response["Error"]["Code"]

            # Objek mungkin dihapus oleh request lain
            # setelah proses listing dilakukan.
            if error_code in {"NoSuchKey", "404", "NotFound"}:
                continue

            raise

    return {
        "orders": orders,
        "pagination": {
            "limit": limit,
            "count": len(orders),
            "has_more": result.get("IsTruncated", False),
            "next_cursor": result.get("NextContinuationToken")
        }
    }

def update_order(order_id: str, data: dict) -> dict:
    """Memperbarui status pesanan secara kondisional."""

    validate_order(data, partial=True)

    order, etag = get_order_with_etag(order_id)

    current_status = order["status"]
    new_status = data["status"]

    validate_status_transition(
        current_status,
        new_status
    )

    if current_status == new_status:
        return order

    order["status"] = new_status
    order["updated_at"] = get_timestamp()

    save_order(order, etag=etag)

    return order

def delete_order(order_id: str) -> dict:
    """Menghapus pesanan CANCELLED secara kondisional."""

    order, etag = get_order_with_etag(order_id)

    if order["status"] != "CANCELLED":
        raise ValueError(
            "Only cancelled orders can be deleted"
        )

    s3 = get_s3_client()

    try:
        s3.delete_object(
            Bucket=get_bucket_name(),
            Key=get_order_key(order_id),
            IfMatch=etag
        )

    except ClientError as error:
        error_code = error.response["Error"]["Code"]

        if error_code in {
            "PreconditionFailed",
            "ConditionalRequestConflict",
            "412",
            "409"
        }:
            raise OrderConflictError(
                "Order has changed. Please refresh and try again"
            ) from error

        raise

    return order