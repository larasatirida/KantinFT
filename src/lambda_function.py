import base64
import binascii
import json
import time
import uuid

from botocore.exceptions import ClientError

from .logger import log_event

from .order_service import (
    create_order,
    get_orders,
    get_order,
    update_order,
    delete_order,
    OrderNotFoundError,
    OrderConflictError
)

from .validators import (
    DEFAULT_PAGE_LIMIT,
    MAX_BODY_SIZE
)


class PayloadTooLargeError(Exception):
    """Ukuran request body melebihi batas."""
    pass


def response(
    status_code: int,
    body: dict,
    extra_headers: dict | None = None
) -> dict:
    """Membentuk HTTP response yang konsisten."""

    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff"
    }

    if extra_headers:
        headers.update(extra_headers)

    return {
        "statusCode": status_code,
        "headers": headers,
        "body": json.dumps(
            body,
            ensure_ascii=False
        )
    }


def parse_body(event: dict) -> dict:
    """Membaca dan memvalidasi JSON request body."""

    body = event.get("body")

    if not isinstance(body, str) or not body.strip():
        raise ValueError("Request body is required")

    if event.get("isBase64Encoded", False):

        max_encoded_size = 4 * (
            (MAX_BODY_SIZE + 2) // 3
        )

        if len(body) > max_encoded_size:
            raise PayloadTooLargeError(
                "Request body exceeds 16 KB"
            )

        try:
            body = base64.b64decode(
                body,
                validate=True
            ).decode("utf-8")

        except (binascii.Error, UnicodeDecodeError):
            raise ValueError(
                "Invalid request body encoding"
            ) from None

    if len(body.encode("utf-8")) > MAX_BODY_SIZE:
        raise PayloadTooLargeError(
            "Request body exceeds 16 KB"
        )

    try:
        data = json.loads(body)

    except json.JSONDecodeError:
        raise ValueError(
            "Invalid JSON request body"
        ) from None

    if not isinstance(data, dict):
        raise ValueError(
            "Request body must be a JSON object"
        )

    return data


def validate_order_id(order_id: str) -> str:
    """Memastikan order ID menggunakan format UUID."""

    try:
        parsed_id = uuid.UUID(order_id)

    except (ValueError, TypeError, AttributeError):
        raise ValueError(
            "Invalid order ID format"
        ) from None

    return str(parsed_id)


def route_request(event: dict) -> dict:
    """Menentukan operasi berdasarkan HTTP method dan path."""

    request_context = event.get("requestContext", {})
    http_context = request_context.get("http", {})

    method = http_context.get("method", "")
    path = event.get("rawPath", "")

    # COLLECTION ENDPOINTS
    if path == "/orders":

        if method == "POST":
            data = parse_body(event)
            order = create_order(data)

            return response(
                201,
                {
                    "message": "Order created successfully",
                    "data": order
                },
                {
                    "Location": f"/orders/{order['order_id']}"
                }
            )

        if method == "GET":
            query = event.get("queryStringParameters") or {}

            result = get_orders(
                limit=query.get(
                    "limit",
                    DEFAULT_PAGE_LIMIT
                ),
                cursor=query.get("cursor")
            )

            return response(200, {
                "message": "Orders retrieved successfully",
                "data": result["orders"],
                "pagination": result["pagination"]
            })

        return response(
            405,
            {"message": "Method not allowed"},
            {"Allow": "GET, POST"}
        )

    # INDIVIDUAL ORDER ENDPOINTS
    path_parts = path.split("/")

    if (
        len(path_parts) == 3
        and path_parts[1] == "orders"
        and path_parts[2]
    ):

        if method not in {"GET", "PUT", "DELETE"}:
            return response(
                405,
                {"message": "Method not allowed"},
                {"Allow": "GET, PUT, DELETE"}
            )

        order_id = validate_order_id(path_parts[2])

        if method == "GET":
            order = get_order(order_id)

            return response(200, {
                "message": "Order retrieved successfully",
                "data": order
            })

        if method == "PUT":
            data = parse_body(event)

            order = update_order(
                order_id,
                data
            )

            return response(200, {
                "message": "Order status updated successfully",
                "data": order
            })

        if method == "DELETE":
            order = delete_order(order_id)

            return response(200, {
                "message": "Order deleted successfully",
                "data": {
                    "order_id": order["order_id"]
                }
            })

    return response(404, {
        "message": "Endpoint not found"
    })


def lambda_handler(event, context):
    """Entry point HTTP API KantinFT."""

    start_time = time.perf_counter()

    request_id = (
        getattr(context, "aws_request_id", None)
        or str(uuid.uuid4())
    )

    method = (
        event.get("requestContext", {})
        .get("http", {})
        .get("method", "UNKNOWN")
    )

    log_event(
        "INFO",
        "request_started",
        request_id=request_id,
        method=method
    )

    try:
        result = route_request(event)

    except PayloadTooLargeError as error:
        result = response(413, {
            "message": str(error)
        })

    except OrderNotFoundError as error:
        result = response(404, {
            "message": str(error)
        })

    except OrderConflictError as error:
        result = response(409, {
            "message": str(error)
        })

    except ValueError as error:
        result = response(400, {
            "message": str(error)
        })

    except ClientError as error:
        error_code = error.response.get(
            "Error", {}
        ).get("Code", "Unknown")

        log_event(
            "ERROR",
            "aws_service_error",
            request_id=request_id,
            operation=error.operation_name,
            error_code=error_code
        )

        result = response(500, {
            "message": "Storage service unavailable"
        })

    except Exception as error:
        log_event(
            "ERROR",
            "unexpected_error",
            request_id=request_id,
            error_type=type(error).__name__
        )

        result = response(500, {
            "message": "Internal server error"
        })

    duration_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2
    )

    status_code = result["statusCode"]

    if status_code >= 500:
        level = "ERROR"
    elif status_code >= 400:
        level = "WARNING"
    else:
        level = "INFO"

    log_event(
        level,
        "request_completed",
        request_id=request_id,
        method=method,
        status_code=status_code,
        duration_ms=duration_ms
    )

    result["headers"]["X-Request-ID"] = request_id

    return result