import logging
import os
import warnings
from logging.config import dictConfig


def configure_logging() -> None:
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    if not isinstance(getattr(logging, log_level, None), int):
        raise ValueError(
            f"Invalid LOG_LEVEL {log_level!r}; expected DEBUG, INFO, WARNING, "
            "ERROR, or CRITICAL"
        )

    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                    "datefmt": "%H:%M:%S",
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "default",
                }
            },
            "root": {
                "handlers": ["console"],
                "level": log_level,
            },
            "loggers": {
                "httpcore": {"level": "WARNING"},
                "httpx": {"level": "WARNING"},
                "huggingface_hub": {"level": "WARNING"},
                "ppocr": {"level": "WARNING"},
                "uvicorn": {"level": "WARNING"},
                "uvicorn.access": {"level": "WARNING"},
                "uvicorn.error": {"level": "WARNING"},
            },
        }
    )

    warnings.filterwarnings(
        "ignore",
        message="No ccache found.*",
        module=r"paddle\.utils\.cpp_extension\.extension_utils",
    )
