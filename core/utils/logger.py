import logging
import os
from datetime import datetime

from django.conf import settings


def setup_logger() -> logging.Logger:
    """
    Configures and returns a dedicated logger instance for the profiler utilities.

    The logger is configured to output to the console (stdout) and to a file named
    'profiler.log', using a simple message format, avoiding timestamps and log levels
    to keep the output clean since the log messages already include contextual emojis and borders.

    Returns:
        logging.Logger: The configured logger instance named "profiler".
    """
    logger = logging.getLogger("profiler")
    logger.setLevel(logging.INFO)

    # Avoid adding multiple handlers if the module is reloaded in the same session
    if not logger.handlers:
        base_dir = getattr(settings, "BASE_DIR", os.getcwd())
        log_file_path = os.path.join(base_dir, "profiler.log")

        console_handler = logging.StreamHandler()
        file_handler = logging.FileHandler(log_file_path, encoding="utf-8")

        formatter = logging.Formatter("%(message)s")
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)

        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

    return logger

logger = setup_logger()

def log_profile_data(title: str, func_name: str, data_lines: list):
    """
    Outputs profiling data blocks in a standardized, DRY (Don't Repeat Yourself)
    format with decorative ASCII borders.

    Args:
        title (str): The emoji-prefixed title representing the type of profile.
        func_name (str): The name of the function that was profiled.
        data_lines (list of str): A list of strings containing the formatted metric lines to log.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logger.info(f"\n{'='*60}")
    logger.info(f"[{timestamp}] {title} - {func_name}")
    logger.info(f"{'-'*60}")
    for line in data_lines:
        logger.info(line)

    logger.info(f"{'='*60}\n")
