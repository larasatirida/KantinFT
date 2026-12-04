import unittest
from unittest.mock import patch
import os

from src.database import (
    get_bucket_name,
    get_order_key,
    get_s3_client
)


class TestDatabase(unittest.TestCase):

    def setUp(self):
        """Membersihkan cache sebelum setiap test."""
        get_s3_client.cache_clear()

    def tearDown(self):
        """Membersihkan cache setelah setiap test."""
        get_s3_client.cache_clear()

    def test_get_bucket_name(self):
        """DB-01: Environment variable tersedia."""

        with patch.dict(
            os.environ,
            {"BUCKET_NAME": "kantinft-test"}
        ):
            self.assertEqual(
                get_bucket_name(),
                "kantinft-test"
            )

    def test_missing_bucket_name(self):
        """DB-02: Environment variable tidak tersedia."""

        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(
                RuntimeError,
                "BUCKET_NAME environment variable is not configured"
            ):
                get_bucket_name()

    def test_empty_bucket_name(self):
        """DB-03: Nama bucket kosong."""

        with patch.dict(
            os.environ,
            {"BUCKET_NAME": ""}
        ):
            with self.assertRaises(RuntimeError):
                get_bucket_name()

    def test_bucket_name_whitespace(self):
        """DB-04: Whitespace pada nama bucket."""

        with patch.dict(
            os.environ,
            {"BUCKET_NAME": "  kantinft-test  "}
        ):
            self.assertEqual(
                get_bucket_name(),
                "kantinft-test"
            )

    def test_get_order_key(self):
        """DB-05: Format S3 object key."""

        order_id = "12345678-1234-1234-1234-123456789abc"

        self.assertEqual(
            get_order_key(order_id),
            f"orders/{order_id}.json"
        )

    @patch("src.database.boto3.client")
    def test_get_s3_client(self, mock_client):
        """DB-06: Pembuatan S3 client."""

        result = get_s3_client()

        mock_client.assert_called_once_with("s3")

        self.assertIs(
            result,
            mock_client.return_value
        )

    @patch("src.database.boto3.client")
    def test_s3_client_reuse(self, mock_client):
        """DB-07: Penggunaan ulang S3 client."""

        first_client = get_s3_client()
        second_client = get_s3_client()

        self.assertIs(
            first_client,
            second_client
        )

        mock_client.assert_called_once_with("s3")


if __name__ == "__main__":
    unittest.main()