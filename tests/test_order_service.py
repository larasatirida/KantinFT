import io
import json
import unittest
import uuid

from unittest.mock import patch
from botocore.exceptions import ClientError

from src.order_service import (
    create_order,
    get_order,
    get_order_with_etag,
    get_orders,
    update_order,
    delete_order,
    OrderNotFoundError,
    OrderConflictError
)


class TestOrderService(unittest.TestCase):

    def setUp(self):
        self.bucket_name = "kantinft-test"

        self.order_id = (
            "12345678-1234-1234-1234-123456789abc"
        )

        self.etag = '"test-etag-123"'

        self.valid_data = {
            "customer_name": "Mahasiswa Test",
            "tenant_name": "Kantin FT",
            "food_name": "Nasi Ayam",
            "quantity": 2,
            "unit_price": 15000,
            "pickup_time": "2026-12-10T12:00:00+07:00"
        }

        self.existing_order = {
            "order_id": self.order_id,
            **self.valid_data,
            "total_price": 30000,
            "status": "PENDING",
            "created_at": "2026-12-04T02:00:00+00:00",
            "updated_at": "2026-12-04T02:00:00+00:00"
        }

        # Mock Amazon S3 client
        self.s3_patcher = patch(
            "src.order_service.get_s3_client"
        )

        self.mock_get_s3 = self.s3_patcher.start()
        self.s3 = self.mock_get_s3.return_value

        # Mock bucket configuration
        self.bucket_patcher = patch(
            "src.order_service.get_bucket_name",
            return_value=self.bucket_name
        )

        self.bucket_patcher.start()

        self.addCleanup(self.s3_patcher.stop)
        self.addCleanup(self.bucket_patcher.stop)

    def mock_s3_object(self, order):
        """Membentuk simulasi response GetObject."""

        return {
            "Body": io.BytesIO(
                json.dumps(order).encode("utf-8")
            ),
            "ETag": self.etag
        }

    def mock_s3_error(self, code, operation):
        """Membentuk simulasi AWS ClientError."""

        return ClientError(
            {
                "Error": {
                    "Code": code,
                    "Message": "Simulated S3 error"
                }
            },
            operation
        )

    # CREATE ORDER

    def test_create_order_success(self):
        """CRUD-01: Pesanan berhasil dibuat."""

        order = create_order(self.valid_data)

        self.assertEqual(order["status"], "PENDING")
        self.assertEqual(order["total_price"], 30000)
        self.assertEqual(order["quantity"], 2)

        self.assertEqual(
            order["customer_name"],
            self.valid_data["customer_name"]
        )

        self.s3.put_object.assert_called_once()

    def test_create_order_generated_fields(self):
        """CRUD-02: Field otomatis dibuat backend."""

        order = create_order(self.valid_data)

        self.assertEqual(
            str(uuid.UUID(order["order_id"])),
            order["order_id"]
        )

        self.assertIn("created_at", order)
        self.assertIn("updated_at", order)

        self.assertEqual(
            order["created_at"],
            order["updated_at"]
        )

    def test_create_order_s3_storage(self):
        """CRUD-03: Data disimpan sebagai JSON di S3."""

        order = create_order(self.valid_data)

        params = self.s3.put_object.call_args.kwargs

        self.assertEqual(
            params["Bucket"],
            self.bucket_name
        )

        self.assertEqual(
            params["Key"],
            f"orders/{order['order_id']}.json"
        )

        self.assertEqual(
            params["ContentType"],
            "application/json"
        )

        self.assertEqual(
            json.loads(params["Body"]),
            order
        )

        self.assertEqual(
            params["IfNoneMatch"],
            "*"
        )

    def test_create_order_normalizes_text(self):
        """CRUD-04: Whitespace pada input dibersihkan."""

        data = {
            **self.valid_data,
            "customer_name": "  Mahasiswa Test  ",
            "food_name": "  Nasi Ayam  "
        }

        order = create_order(data)

        self.assertEqual(
            order["customer_name"],
            "Mahasiswa Test"
        )

        self.assertEqual(
            order["food_name"],
            "Nasi Ayam"
        )

    def test_create_order_invalid_data(self):
        """CRUD-05: Input invalid tidak disimpan."""

        data = {
            **self.valid_data,
            "quantity": -1
        }

        with self.assertRaises(ValueError):
            create_order(data)

        self.s3.put_object.assert_not_called()

    def test_create_order_conflict(self):
        """CRUD-06: Konflik conditional creation."""

        self.s3.put_object.side_effect = (
            self.mock_s3_error(
                "PreconditionFailed",
                "PutObject"
            )
        )

        with self.assertRaises(OrderConflictError):
            create_order(self.valid_data)

    # READ ORDER

    def test_get_order_success(self):
        """CRUD-07: Detail pesanan berhasil diambil."""

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        result = get_order(self.order_id)

        self.assertEqual(
            result,
            self.existing_order
        )

        self.s3.get_object.assert_called_once_with(
            Bucket=self.bucket_name,
            Key=f"orders/{self.order_id}.json"
        )

    def test_get_order_with_etag(self):
        """CRUD-08: Data dan ETag berhasil diambil."""

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        order, etag = get_order_with_etag(
            self.order_id
        )

        self.assertEqual(
            order,
            self.existing_order
        )

        self.assertEqual(etag, self.etag)

    def test_get_order_not_found(self):
        """CRUD-09: Pesanan tidak ditemukan."""

        self.s3.get_object.side_effect = (
            self.mock_s3_error(
                "NoSuchKey",
                "GetObject"
            )
        )

        with self.assertRaises(OrderNotFoundError):
            get_order(self.order_id)

    def test_get_order_access_denied(self):
        """CRUD-10: AccessDenied bukan NotFound."""

        self.s3.get_object.side_effect = (
            self.mock_s3_error(
                "AccessDenied",
                "GetObject"
            )
        )

        with self.assertRaises(ClientError):
            get_order(self.order_id)

    # LIST ORDERS & PAGINATION

    def test_get_orders_success(self):
        """CRUD-11: Daftar pesanan berhasil diambil."""

        self.s3.list_objects_v2.return_value = {
            "Contents": [
                {
                    "Key": (
                        f"orders/{self.order_id}.json"
                    )
                }
            ],
            "IsTruncated": False
        }

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        result = get_orders()

        self.assertEqual(
            result["orders"],
            [self.existing_order]
        )

        self.assertEqual(
            result["pagination"],
            {
                "limit": 20,
                "count": 1,
                "has_more": False,
                "next_cursor": None
            }
        )

        self.s3.list_objects_v2.assert_called_once_with(
            Bucket=self.bucket_name,
            Prefix="orders/",
            MaxKeys=20
        )

    def test_get_orders_empty(self):
        """CRUD-12: Bucket belum memiliki pesanan."""

        self.s3.list_objects_v2.return_value = {
            "IsTruncated": False
        }

        result = get_orders()

        self.assertEqual(result["orders"], [])

        self.assertEqual(
            result["pagination"]["count"],
            0
        )

        self.s3.get_object.assert_not_called()

    def test_get_orders_pagination(self):
        """CRUD-13: Cursor halaman berikutnya."""

        self.s3.list_objects_v2.return_value = {
            "Contents": [
                {
                    "Key": (
                        f"orders/{self.order_id}.json"
                    )
                }
            ],
            "IsTruncated": True,
            "NextContinuationToken": "next-token"
        }

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        result = get_orders(
            limit=1,
            cursor="previous-token"
        )

        self.s3.list_objects_v2.assert_called_once_with(
            Bucket=self.bucket_name,
            Prefix="orders/",
            MaxKeys=1,
            ContinuationToken="previous-token"
        )

        self.assertTrue(
            result["pagination"]["has_more"]
        )

        self.assertEqual(
            result["pagination"]["next_cursor"],
            "next-token"
        )

    def test_get_orders_invalid_limit(self):
        """CRUD-14: Limit tidak valid ditolak."""

        with self.assertRaises(ValueError):
            get_orders(limit=101)

        self.s3.list_objects_v2.assert_not_called()

    def test_get_orders_invalid_cursor(self):
        """CRUD-15: Cursor tidak valid menurut S3."""

        self.s3.list_objects_v2.side_effect = (
            self.mock_s3_error(
                "InvalidArgument",
                "ListObjectsV2"
            )
        )

        with self.assertRaisesRegex(
            ValueError,
            "Invalid pagination cursor"
        ):
            get_orders(cursor="invalid-token")

    def test_get_orders_skip_invalid_objects(self):
        """CRUD-16: File non-JSON dan objek terhapus."""

        self.s3.list_objects_v2.return_value = {
            "Contents": [
                {"Key": "orders/readme.txt"},
                {"Key": "orders/deleted.json"},
                {
                    "Key": (
                        f"orders/{self.order_id}.json"
                    )
                }
            ],
            "IsTruncated": False
        }

        self.s3.get_object.side_effect = [
            self.mock_s3_error(
                "NoSuchKey",
                "GetObject"
            ),
            self.mock_s3_object(self.existing_order)
        ]

        result = get_orders()

        self.assertEqual(
            result["orders"],
            [self.existing_order]
        )

        self.assertEqual(
            self.s3.get_object.call_count,
            2
        )

    # UPDATE ORDER
    def test_update_order_success(self):
        """CRUD-17: Status berhasil diperbarui."""

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        result = update_order(
            self.order_id,
            {"status": "PROCESSING"}
        )

        self.assertEqual(
            result["status"],
            "PROCESSING"
        )

        self.assertEqual(
            result["total_price"],
            self.existing_order["total_price"]
        )

        self.assertEqual(
            result["created_at"],
            self.existing_order["created_at"]
        )

        self.assertNotEqual(
            result["updated_at"],
            self.existing_order["updated_at"]
        )

        params = self.s3.put_object.call_args.kwargs

        self.assertEqual(
            params["IfMatch"],
            self.etag
        )

        self.assertEqual(
            json.loads(params["Body"]),
            result
        )

    def test_update_order_immutable_fields(self):
        """CRUD-18: Detail pesanan tidak dapat diubah."""

        with self.assertRaises(ValueError):
            update_order(
                self.order_id,
                {"quantity": 5}
            )

        self.s3.get_object.assert_not_called()
        self.s3.put_object.assert_not_called()

    def test_update_order_invalid_transition(self):
        """CRUD-19: Status tidak boleh melompat."""

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        with self.assertRaises(ValueError):
            update_order(
                self.order_id,
                {"status": "COMPLETED"}
            )

        self.s3.put_object.assert_not_called()

    def test_update_order_same_status(self):
        """CRUD-20: Status sama tidak memicu write."""

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        result = update_order(
            self.order_id,
            {"status": "PENDING"}
        )

        self.assertEqual(
            result,
            self.existing_order
        )

        self.s3.put_object.assert_not_called()

    def test_cancel_pending_order(self):
        """CRUD-21: Pesanan pending dapat dibatalkan."""

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        result = update_order(
            self.order_id,
            {"status": "CANCELLED"}
        )

        self.assertEqual(
            result["status"],
            "CANCELLED"
        )

        self.s3.put_object.assert_called_once()

    def test_update_order_concurrency_conflict(self):
        """CRUD-22: Perubahan bersamaan ditangani."""

        self.s3.get_object.return_value = (
            self.mock_s3_object(self.existing_order)
        )

        self.s3.put_object.side_effect = (
            self.mock_s3_error(
                "PreconditionFailed",
                "PutObject"
            )
        )

        with self.assertRaises(OrderConflictError):
            update_order(
                self.order_id,
                {"status": "PROCESSING"}
            )

    # DELETE ORDER
    def test_delete_cancelled_order(self):
        """CRUD-23: Pesanan cancelled dapat dihapus."""

        cancelled_order = {
            **self.existing_order,
            "status": "CANCELLED"
        }

        self.s3.get_object.return_value = (
            self.mock_s3_object(cancelled_order)
        )

        result = delete_order(self.order_id)

        self.assertEqual(
            result,
            cancelled_order
        )

        self.s3.delete_object.assert_called_once_with(
            Bucket=self.bucket_name,
            Key=f"orders/{self.order_id}.json",
            IfMatch=self.etag
        )

    def test_delete_active_order(self):
        """CRUD-24: Pesanan non-cancelled tidak dihapus."""

        for status in [
            "PENDING",
            "PROCESSING",
            "READY",
            "COMPLETED"
        ]:
            with self.subTest(status=status):

                order = {
                    **self.existing_order,
                    "status": status
                }

                self.s3.get_object.return_value = (
                    self.mock_s3_object(order)
                )

                with self.assertRaisesRegex(
                    ValueError,
                    "Only cancelled orders can be deleted"
                ):
                    delete_order(self.order_id)

        self.s3.delete_object.assert_not_called()

    def test_delete_order_not_found(self):
        """CRUD-25: Pesanan tidak ditemukan."""

        self.s3.get_object.side_effect = (
            self.mock_s3_error(
                "NoSuchKey",
                "GetObject"
            )
        )

        with self.assertRaises(OrderNotFoundError):
            delete_order(self.order_id)

        self.s3.delete_object.assert_not_called()

    def test_delete_order_concurrency_conflict(self):
        """CRUD-26: Konflik conditional delete."""

        cancelled_order = {
            **self.existing_order,
            "status": "CANCELLED"
        }

        self.s3.get_object.return_value = (
            self.mock_s3_object(cancelled_order)
        )

        self.s3.delete_object.side_effect = (
            self.mock_s3_error(
                "PreconditionFailed",
                "DeleteObject"
            )
        )

        with self.assertRaises(OrderConflictError):
            delete_order(self.order_id)


if __name__ == "__main__":
    unittest.main()