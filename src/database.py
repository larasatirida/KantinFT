import os
from functools import lru_cache

import boto3


ORDERS_PREFIX = "orders/"


def get_bucket_name() -> str:
    """Mengambil nama bucket dari environment variable."""

    bucket_name = os.getenv("BUCKET_NAME", "").strip()

    if not bucket_name:
        raise RuntimeError(
            "BUCKET_NAME environment variable is not configured"
        )

    return bucket_name


@lru_cache(maxsize=1)
def get_s3_client():
    """Membuat dan menggunakan kembali Amazon S3 client."""

    return boto3.client("s3")


def get_order_key(order_id: str) -> str:
    """Menghasilkan object key untuk data pesanan."""

    return f"{ORDERS_PREFIX}{order_id}.json"