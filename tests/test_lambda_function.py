import base64
import json
import unittest

from unittest.mock import patch, Mock
from botocore.exceptions import ClientError

from src.lambda_function import lambda_handler

from src.order_service import (
    OrderNotFoundError,
    OrderConflictError
)


class TestLambdaFunction(unittest.TestCase):

    def setUp(self):
        self.order_id = (
            "12345678-1234-1234-1234-123456789abc"
        )

        self.order_path = f"/orders/{self.order_id}"

        self.valid_data = {
            "customer_name": "Mahasiswa Test",
            "tenant_name": "Kantin FT",
            "food_name": "Nasi Ayam",
            "quantity": 2,
            "unit_price": 15000,
            "pickup_time": "2026-12-10T12:00:00+07:00"
        }

        self.order = {
            "order_id": self.order_id,
            **self.valid_data,
            "total_price": 30000,
            "status": "PENDING",
            "created_at": "2026-12-04T02:00:00+00:00",
            "updated_at": "2026-12-04T02:00:00+00:00"
        }

        self.context = Mock()
        self.context.aws_request_id = "test-request-123"

        self.log_patcher = patch(
            "src.lambda_function.log_event"
        )

        self.mock_log = self.log_patcher.start()
        self.addCleanup(self.log_patcher.stop)

    def make_event(
        self,
        method,
        path,
        body=None,
        query=None,
        encoded=False
    ):
        """Membentuk simulasi event Lambda Function URL."""

        return {
            "version": "2.0",
            "requestContext": {
                "http": {
                    "method": method
                }
            },
            "rawPath": path,
            "body": body,
            "queryStringParameters": query,
            "isBase64Encoded": encoded
        }

    def get_body(self, result):
        """Mengubah response body menjadi dictionary."""
        return json.loads(result["body"])

    # ==========================================
    # SUCCESSFUL CRUD ENDPOINTS
    # ==========================================

    @patch("src.lambda_function.create_order")
    def test_create_order_endpoint(self, mock_create):
        """API-01: POST /orders berhasil."""

        mock_create.return_value = self.order

        event = self.make_event(
            "POST",
            "/orders",
            json.dumps(self.valid_data)
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 201)

        self.assertEqual(
            self.get_body(result)["data"],
            self.order
        )

        self.assertEqual(
            result["headers"]["Location"],
            self.order_path
        )

        mock_create.assert_called_once_with(
            self.valid_data
        )

    @patch("src.lambda_function.get_orders")
    def test_get_orders_endpoint(self, mock_get):
        """API-02: GET /orders berhasil."""

        pagination = {
            "limit": 20,
            "count": 1,
            "has_more": False,
            "next_cursor": None
        }

        mock_get.return_value = {
            "orders": [self.order],
            "pagination": pagination
        }

        event = self.make_event("GET", "/orders")

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 200)

        self.assertEqual(
            self.get_body(result)["data"],
            [self.order]
        )

        self.assertEqual(
            self.get_body(result)["pagination"],
            pagination
        )

        mock_get.assert_called_once_with(
            limit=20,
            cursor=None
        )

    @patch("src.lambda_function.get_order")
    def test_get_order_detail_endpoint(self, mock_get):
        """API-03: GET /orders/{id} berhasil."""

        mock_get.return_value = self.order

        event = self.make_event(
            "GET",
            self.order_path
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 200)

        self.assertEqual(
            self.get_body(result)["data"],
            self.order
        )

        mock_get.assert_called_once_with(
            self.order_id
        )

    @patch("src.lambda_function.update_order")
    def test_update_order_endpoint(self, mock_update):
        """API-04: PUT /orders/{id} berhasil."""

        mock_update.return_value = {
            **self.order,
            "status": "PROCESSING"
        }

        event = self.make_event(
            "PUT",
            self.order_path,
            json.dumps({"status": "PROCESSING"})
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 200)

        self.assertEqual(
            self.get_body(result)["data"]["status"],
            "PROCESSING"
        )

        mock_update.assert_called_once_with(
            self.order_id,
            {"status": "PROCESSING"}
        )

    @patch("src.lambda_function.delete_order")
    def test_delete_order_endpoint(self, mock_delete):
        """API-05: DELETE /orders/{id} berhasil."""

        mock_delete.return_value = {
            **self.order,
            "status": "CANCELLED"
        }

        event = self.make_event(
            "DELETE",
            self.order_path
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 200)

        self.assertEqual(
            self.get_body(result)["data"]["order_id"],
            self.order_id
        )

        mock_delete.assert_called_once_with(
            self.order_id
        )

    # ROUTING & REQUEST VALIDATION
    def test_unknown_endpoint(self):
        """API-06: Endpoint tidak ditemukan."""

        event = self.make_event("GET", "/unknown")

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 404)

    def test_unsupported_collection_method(self):
        """API-07: Method collection tidak didukung."""

        event = self.make_event("PATCH", "/orders")

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 405)

        self.assertEqual(
            result["headers"]["Allow"],
            "GET, POST"
        )

    def test_unsupported_detail_method(self):
        """API-08: Method detail tidak didukung."""

        event = self.make_event(
            "POST",
            self.order_path
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 405)

        self.assertEqual(
            result["headers"]["Allow"],
            "GET, PUT, DELETE"
        )

    def test_invalid_order_id(self):
        """API-09: UUID tidak valid."""

        event = self.make_event(
            "GET",
            "/orders/abc123"
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 400)

        self.assertEqual(
            self.get_body(result)["message"],
            "Invalid order ID format"
        )

    def test_missing_request_body(self):
        """API-10: Request body kosong."""

        event = self.make_event("POST", "/orders")

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 400)

        self.assertEqual(
            self.get_body(result)["message"],
            "Request body is required"
        )

    def test_malformed_json(self):
        """API-11: JSON tidak valid."""

        event = self.make_event(
            "POST",
            "/orders",
            "{invalid-json"
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 400)

        self.assertEqual(
            self.get_body(result)["message"],
            "Invalid JSON request body"
        )

    def test_non_object_json(self):
        """API-12: JSON body bukan object."""

        for body in ["[]", "null", "123", '"text"']:
            with self.subTest(body=body):

                event = self.make_event(
                    "POST",
                    "/orders",
                    body
                )

                result = lambda_handler(
                    event,
                    self.context
                )

                self.assertEqual(
                    result["statusCode"],
                    400
                )

    @patch("src.lambda_function.create_order")
    def test_base64_encoded_body(self, mock_create):
        """API-13: Body Base64 berhasil dibaca."""

        mock_create.return_value = self.order

        encoded_body = base64.b64encode(
            json.dumps(self.valid_data).encode("utf-8")
        ).decode("ascii")

        event = self.make_event(
            "POST",
            "/orders",
            encoded_body,
            encoded=True
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 201)

        mock_create.assert_called_once_with(
            self.valid_data
        )

    def test_invalid_base64_body(self):
        """API-14: Encoding Base64 tidak valid."""

        event = self.make_event(
            "POST",
            "/orders",
            "%%%invalid%%%",
            encoded=True
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 400)

    @patch("src.lambda_function.get_orders")
    def test_pagination_query_parameters(self, mock_get):
        """API-15: Limit dan cursor diteruskan."""

        mock_get.return_value = {
            "orders": [],
            "pagination": {
                "limit": 5,
                "count": 0,
                "has_more": False,
                "next_cursor": None
            }
        }

        event = self.make_event(
            "GET",
            "/orders",
            query={
                "limit": "5",
                "cursor": "example-token"
            }
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 200)

        mock_get.assert_called_once_with(
            limit="5",
            cursor="example-token"
        )

    # ERROR & FAILURE HANDLING
    @patch("src.lambda_function.create_order")
    def test_validation_error(self, mock_create):
        """API-16: Business validation error."""

        mock_create.side_effect = ValueError(
            "quantity must be a positive integer"
        )

        event = self.make_event(
            "POST",
            "/orders",
            json.dumps(self.valid_data)
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 400)

        self.assertEqual(
            self.get_body(result)["message"],
            "quantity must be a positive integer"
        )

    @patch("src.lambda_function.get_order")
    def test_order_not_found(self, mock_get):
        """API-17: Pesanan tidak ditemukan."""

        mock_get.side_effect = OrderNotFoundError(
            "Order not found"
        )

        event = self.make_event(
            "GET",
            self.order_path
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 404)

    @patch("src.lambda_function.update_order")
    def test_order_conflict(self, mock_update):
        """API-18: Concurrency conflict."""

        mock_update.side_effect = OrderConflictError(
            "Order has changed. Please refresh and try again"
        )

        event = self.make_event(
            "PUT",
            self.order_path,
            json.dumps({"status": "PROCESSING"})
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 409)

    @patch("src.lambda_function.get_orders")
    def test_aws_service_error(self, mock_get):
        """API-19: Simulasi kegagalan AWS S3."""

        mock_get.side_effect = ClientError(
            {
                "Error": {
                    "Code": "AccessDenied",
                    "Message": "Sensitive internal details"
                }
            },
            "ListObjectsV2"
        )

        event = self.make_event("GET", "/orders")

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 500)

        self.assertEqual(
            self.get_body(result)["message"],
            "Storage service unavailable"
        )

        self.assertNotIn(
            "Sensitive internal details",
            result["body"]
        )

        self.mock_log.assert_any_call(
            "ERROR",
            "aws_service_error",
            request_id="test-request-123",
            operation="ListObjectsV2",
            error_code="AccessDenied"
        )

    @patch("src.lambda_function.get_orders")
    def test_unexpected_error(self, mock_get):
        """API-20: Unexpected internal error."""

        mock_get.side_effect = RuntimeError(
            "Sensitive internal configuration"
        )

        event = self.make_event("GET", "/orders")

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 500)

        self.assertEqual(
            self.get_body(result)["message"],
            "Internal server error"
        )

        self.assertNotIn(
            "Sensitive internal configuration",
            result["body"]
        )

    # ==========================================
    # SECURITY & OBSERVABILITY
    # ==========================================

    @patch("src.lambda_function.create_order")
    def test_payload_size_limit(self, mock_create):
        """API-21: Payload terlalu besar ditolak."""

        event = self.make_event(
            "POST",
            "/orders",
            "x" * 20000
        )

        result = lambda_handler(event, self.context)

        self.assertEqual(result["statusCode"], 413)

        mock_create.assert_not_called()

    def test_security_headers(self):
        """API-22: Security headers tersedia."""

        event = self.make_event("GET", "/unknown")

        result = lambda_handler(event, self.context)

        headers = result["headers"]

        self.assertEqual(
            headers["Content-Type"],
            "application/json; charset=utf-8"
        )

        self.assertEqual(
            headers["Cache-Control"],
            "no-store"
        )

        self.assertEqual(
            headers["X-Content-Type-Options"],
            "nosniff"
        )

    def test_request_id_header(self):
        """API-23: Request ID tersedia pada response."""

        event = self.make_event("GET", "/unknown")

        result = lambda_handler(event, self.context)

        self.assertEqual(
            result["headers"]["X-Request-ID"],
            "test-request-123"
        )

    def test_structured_request_logging(self):
        """API-24: Request tracking dan duration."""

        event = self.make_event("GET", "/unknown")

        lambda_handler(event, self.context)

        self.mock_log.assert_any_call(
            "INFO",
            "request_started",
            request_id="test-request-123",
            method="GET"
        )

        completed = self.mock_log.call_args_list[-1]

        self.assertEqual(
            completed.args,
            ("WARNING", "request_completed")
        )

        self.assertEqual(
            completed.kwargs["request_id"],
            "test-request-123"
        )

        self.assertEqual(
            completed.kwargs["status_code"],
            404
        )

        self.assertGreaterEqual(
            completed.kwargs["duration_ms"],
            0
        )

    @patch("src.lambda_function.create_order")
    def test_sensitive_data_not_logged(self, mock_create):
        """API-25: Data pesanan tidak masuk log."""

        mock_create.return_value = self.order

        event = self.make_event(
            "POST",
            "/orders",
            json.dumps(self.valid_data)
        )

        lambda_handler(event, self.context)

        logged_data = str(
            self.mock_log.call_args_list
        )

        for value in [
            "Mahasiswa Test",
            "Kantin FT",
            "Nasi Ayam",
            "customer_name",
            "unit_price"
        ]:
            with self.subTest(value=value):
                self.assertNotIn(
                    value,
                    logged_data
                )

if __name__ == "__main__":
    unittest.main()