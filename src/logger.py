import json
import logging
from datetime import datetime, timezone


logger = logging.getLogger("kantinft")
logger.setLevel(logging.INFO)


def log_event(level: str, event: str, **details) -> None:
    """Mencatat aktivitas aplikasi dalam format JSON."""

    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "KantinFT",
        "level": level.upper(),
        "event": event,
        **details
    }

    log_level = getattr(
        logging,
        level.upper(),
        logging.INFO
    )

    logger.log(
        log_level,
        json.dumps(payload, ensure_ascii=False)
    )