import unittest

from src.validators import (
    validate_order,
    validate_status_transition,
    validate_pagination
)


class TestCreateOrderValidation(unittest.TestCase):

    def setUp(self):
        self.valid_order = {
            "customer_name": "Mahasiswa Test",
            "tenant_name": "Kantin FT",
            "food_name": "Nasi Ayam",
            "quantity": 2,
            "unit_price": 15000,
            "pickup_time": "2026-12-10T12:00:00+07:00"
        }

    def test_valid_order(self):
        """VAL-01: Data pesanan valid."""
        self.assertIsNone(
            validate_order(self.valid_order)
        )

    def test_missing_required_field(self):
        """VAL-02: Field wajib tidak tersedia."""
        for field in self.valid_order:
            with self.subTest(field=field):
                data = self.valid_order.copy()
                del data[field]

                with self.assertRaisesRegex(
                    ValueError,
                    "Missing required fields"
                ):
                    validate_order(data)

    def test_unknown_field(self):
        """VAL-03: Field tambahan tidak diperbolehkan."""
        data = {
            **self.valid_order,
            "unknown_field": "test"
        }

        with self.assertRaisesRegex(
            ValueError,
            "Unknown fields"
        ):
            validate_order(data)

    def test_non_object_body(self):
        """VAL-04: Body harus berupa JSON object."""
        for value in [None, [], "test", 123]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_order(value)

    def test_empty_text_fields(self):
        """VAL-05: Text field tidak boleh kosong."""
        for field in [
            "customer_name",
            "tenant_name",
            "food_name"
        ]:
            with self.subTest(field=field):
                data = {
                    **self.valid_order,
                    field: "   "
                }

                with self.assertRaises(ValueError):
                    validate_order(data)

    def test_invalid_text_type(self):
        """VAL-06: Text field harus berupa string."""
        data = {
            **self.valid_order,
            "customer_name": 123
        }

        with self.assertRaises(ValueError):
            validate_order(data)

    def test_text_length_limit(self):
        """VAL-07: Panjang teks maksimal 100 karakter."""
        data = {
            **self.valid_order,
            "food_name": "a" * 101
        }

        with self.assertRaisesRegex(
            ValueError,
            "cannot exceed 100"
        ):
            validate_order(data)

    def test_invalid_quantity(self):
        """VAL-08: Quantity harus bilangan bulat positif."""
        for value in [0, -1, 1.5, "2", True]:
            with self.subTest(quantity=value):
                data = {
                    **self.valid_order,
                    "quantity": value
                }

                with self.assertRaises(ValueError):
                    validate_order(data)

    def test_quantity_limit(self):
        """VAL-09: Quantity maksimal 50."""
        data = {
            **self.valid_order,
            "quantity": 51
        }

        with self.assertRaisesRegex(
            ValueError,
            "quantity cannot exceed 50"
        ):
            validate_order(data)

    def test_invalid_unit_price(self):
        """VAL-10: Harga harus bilangan bulat positif."""
        for value in [0, -1000, 1.5, "15000", True]:
            with self.subTest(unit_price=value):
                data = {
                    **self.valid_order,
                    "unit_price": value
                }

                with self.assertRaises(ValueError):
                    validate_order(data)

    def test_unit_price_limit(self):
        """VAL-11: Harga maksimal Rp1.000.000."""
        data = {
            **self.valid_order,
            "unit_price": 1000001
        }

        with self.assertRaisesRegex(
            ValueError,
            "unit_price cannot exceed 1000000"
        ):
            validate_order(data)

    def test_invalid_pickup_time(self):
        """VAL-12: Format pickup time tidak valid."""
        for value in [
            "besok",
            "2026-12-10",
            "2026-13-40T12:00:00+07:00",
            123
        ]:
            with self.subTest(pickup_time=value):
                data = {
                    **self.valid_order,
                    "pickup_time": value
                }

                with self.assertRaises(ValueError):
                    validate_order(data)

    def test_pickup_time_without_timezone(self):
        """VAL-13: Pickup time wajib memiliki timezone."""
        data = {
            **self.valid_order,
            "pickup_time": "2026-12-10T12:00:00"
        }

        with self.assertRaisesRegex(
            ValueError,
            "timezone"
        ):
            validate_order(data)

    def test_client_cannot_set_status(self):
        """VAL-14: Status awal ditentukan backend."""
        data = {
            **self.valid_order,
            "status": "COMPLETED"
        }

        with self.assertRaises(ValueError):
            validate_order(data)

    def test_client_cannot_set_total_price(self):
        """VAL-15: Total harga ditentukan backend."""
        data = {
            **self.valid_order,
            "total_price": 1
        }

        with self.assertRaises(ValueError):
            validate_order(data)

    def test_client_cannot_set_generated_fields(self):
        """VAL-16: Field otomatis tidak boleh diatur client."""
        for field in [
            "order_id",
            "created_at",
            "updated_at"
        ]:
            with self.subTest(field=field):
                data = {
                    **self.valid_order,
                    field: "manual-value"
                }

                with self.assertRaises(ValueError):
                    validate_order(data)

    def test_valid_boundary_values(self):
        """VAL-17: Nilai minimum dan maksimum diterima."""
        for quantity, price in [
            (1, 1),
            (50, 1000000)
        ]:
            with self.subTest(
                quantity=quantity,
                price=price
            ):
                data = {
                    **self.valid_order,
                    "quantity": quantity,
                    "unit_price": price
                }

                self.assertIsNone(
                    validate_order(data)
                )


class TestUpdateOrderValidation(unittest.TestCase):

    def test_valid_status_update(self):
        """VAL-18: Update status valid."""
        for status in [
            "PENDING",
            "PROCESSING",
            "READY",
            "COMPLETED",
            "CANCELLED"
        ]:
            with self.subTest(status=status):
                self.assertIsNone(
                    validate_order(
                        {"status": status},
                        partial=True
                    )
                )

    def test_invalid_status(self):
        """VAL-19: Status di luar pilihan ditolak."""
        for status in [
            "INVALID",
            "pending",
            "",
            123,
            None
        ]:
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    validate_order(
                        {"status": status},
                        partial=True
                    )

    def test_empty_update(self):
        """VAL-20: Update kosong ditolak."""
        with self.assertRaisesRegex(
            ValueError,
            "Update data cannot be empty"
        ):
            validate_order({}, partial=True)

    def test_immutable_order_fields(self):
        """VAL-21: Detail pesanan tidak dapat diubah."""
        fields = [
            "customer_name",
            "tenant_name",
            "food_name",
            "quantity",
            "unit_price",
            "total_price",
            "pickup_time",
            "order_id",
            "created_at",
            "updated_at"
        ]

        for field in fields:
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    validate_order(
                        {field: "new-value"},
                        partial=True
                    )

    def test_status_with_immutable_field(self):
        """VAL-22: Update campuran tetap ditolak."""
        with self.assertRaises(ValueError):
            validate_order(
                {
                    "status": "PROCESSING",
                    "quantity": 5
                },
                partial=True
            )


class TestStatusTransition(unittest.TestCase):

    def test_valid_forward_transitions(self):
        """VAL-23: Alur pemrosesan pesanan valid."""
        transitions = [
            ("PENDING", "PROCESSING"),
            ("PROCESSING", "READY"),
            ("READY", "COMPLETED")
        ]

        for current, new in transitions:
            with self.subTest(current=current, new=new):
                self.assertIsNone(
                    validate_status_transition(current, new)
                )

    def test_cancel_pending_order(self):
        """VAL-24: Pesanan pending boleh dibatalkan."""
        self.assertIsNone(
            validate_status_transition(
                "PENDING",
                "CANCELLED"
            )
        )

    def test_cannot_skip_status(self):
        """VAL-25: Tidak boleh melompati status."""
        transitions = [
            ("PENDING", "READY"),
            ("PENDING", "COMPLETED"),
            ("PROCESSING", "COMPLETED")
        ]

        for current, new in transitions:
            with self.subTest(current=current, new=new):
                with self.assertRaises(ValueError):
                    validate_status_transition(current, new)

    def test_cannot_move_backward(self):
        """VAL-26: Status tidak boleh mundur."""
        transitions = [
            ("PROCESSING", "PENDING"),
            ("READY", "PROCESSING"),
            ("READY", "PENDING")
        ]

        for current, new in transitions:
            with self.subTest(current=current, new=new):
                with self.assertRaises(ValueError):
                    validate_status_transition(current, new)

    def test_cannot_cancel_after_processing(self):
        """VAL-27: Pembatalan setelah diproses ditolak."""
        for status in [
            "PROCESSING",
            "READY",
            "COMPLETED"
        ]:
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    validate_status_transition(
                        status,
                        "CANCELLED"
                    )

    def test_terminal_status_cannot_change(self):
        """VAL-28: Status final tidak dapat diubah."""
        statuses = [
            "PENDING",
            "PROCESSING",
            "READY",
            "COMPLETED",
            "CANCELLED"
        ]

        for current in ["COMPLETED", "CANCELLED"]:
            for new in statuses:
                if current == new:
                    continue

                with self.subTest(
                    current=current,
                    new=new
                ):
                    with self.assertRaises(ValueError):
                        validate_status_transition(
                            current,
                            new
                        )

    def test_same_status_is_allowed(self):
        """VAL-29: Update ke status sama diperbolehkan."""
        for status in [
            "PENDING",
            "PROCESSING",
            "READY",
            "COMPLETED",
            "CANCELLED"
        ]:
            with self.subTest(status=status):
                self.assertIsNone(
                    validate_status_transition(
                        status,
                        status
                    )
                )


class TestPaginationValidation(unittest.TestCase):

    def test_valid_integer_limit(self):
        """VAL-30: Limit integer valid."""
        self.assertEqual(
            validate_pagination(20),
            (20, None)
        )

    def test_valid_string_limit(self):
        """VAL-31: Limit string dari query parameter."""
        self.assertEqual(
            validate_pagination("20"),
            (20, None)
        )

    def test_invalid_limit_type(self):
        """VAL-32: Tipe limit tidak valid."""
        for value in [
            "abc",
            "1.5",
            1.5,
            True,
            None
        ]:
            with self.subTest(limit=value):
                with self.assertRaises(ValueError):
                    validate_pagination(value)

    def test_limit_out_of_range(self):
        """VAL-33: Limit di luar rentang ditolak."""
        for value in [0, -1, 101, 1000]:
            with self.subTest(limit=value):
                with self.assertRaises(ValueError):
                    validate_pagination(value)

    def test_valid_cursor(self):
        """VAL-34: Cursor valid diterima."""
        self.assertEqual(
            validate_pagination(
                20,
                "example-token"
            ),
            (20, "example-token")
        )

    def test_invalid_cursor(self):
        """VAL-35: Cursor kosong atau tipe salah."""
        for value in ["", "   ", 123, True]:
            with self.subTest(cursor=value):
                with self.assertRaises(ValueError):
                    validate_pagination(20, value)


if __name__ == "__main__":
    unittest.main()