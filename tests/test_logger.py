import json
import logging
import unittest

from datetime import datetime
from src.logger import log_event


class TestLogger(unittest.TestCase):

    def test_structured_log_format(self):
        """LOG-01: Log menggunakan format JSON."""

        with self.assertLogs(
            "kantinft",
            level="INFO"
        ) as captured:

            log_event(
                "INFO",
                "request_started",
                request_id="test-123",
                method="GET"
            )

        payload = json.loads(
            captured.records[0].getMessage()
        )

        self.assertEqual(
            payload["service"],
            "KantinFT"
        )

        self.assertEqual(
            payload["level"],
            "INFO"
        )

        self.assertEqual(
            payload["event"],
            "request_started"
        )

        self.assertEqual(
            payload["request_id"],
            "test-123"
        )

        self.assertEqual(
            payload["method"],
            "GET"
        )

        timestamp = datetime.fromisoformat(
            payload["timestamp"]
        )

        self.assertIsNotNone(
            timestamp.utcoffset()
        )

    def test_logging_levels(self):
        """LOG-02: Logging level sesuai severity."""

        levels = {
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR
        }

        for level, expected in levels.items():

            with self.subTest(level=level):

                with self.assertLogs(
                    "kantinft",
                    level="INFO"
                ) as captured:

                    log_event(
                        level,
                        "test_event"
                    )

                self.assertEqual(
                    captured.records[0].levelno,
                    expected
                )

    def test_lowercase_logging_level(self):
        """LOG-03: Lowercase level dinormalisasi."""

        with self.assertLogs(
            "kantinft",
            level="INFO"
        ) as captured:

            log_event(
                "warning",
                "test_warning"
            )

        payload = json.loads(
            captured.records[0].getMessage()
        )

        self.assertEqual(
            payload["level"],
            "WARNING"
        )

        self.assertEqual(
            captured.records[0].levelno,
            logging.WARNING
        )

    def test_additional_log_details(self):
        """LOG-04: Detail request tercatat."""

        with self.assertLogs(
            "kantinft",
            level="INFO"
        ) as captured:

            log_event(
                "INFO",
                "request_completed",
                request_id="test-123",
                status_code=200,
                duration_ms=15.25
            )

        payload = json.loads(
            captured.records[0].getMessage()
        )

        self.assertEqual(
            payload["status_code"],
            200
        )

        self.assertEqual(
            payload["duration_ms"],
            15.25
        )

    def test_unknown_logging_level(self):
        """LOG-05: Level tidak dikenal fallback ke INFO."""

        with self.assertLogs(
            "kantinft",
            level="INFO"
        ) as captured:

            log_event(
                "UNKNOWN",
                "test_event"
            )

        self.assertEqual(
            captured.records[0].levelno,
            logging.INFO
        )


if __name__ == "__main__":
    unittest.main()