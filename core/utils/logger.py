import logging
import os
from datetime import datetime
from typing import Optional

from django.conf import settings


def get_tool_name_from_instance(instance) -> str:
    """
    Extracts the tool name (csv, pandas, openpyxlsx) from the given class instance.
    If the instance is the import service, it checks the injected parser.
    """
    if not instance:
        return "profiler"

    cls_name = instance.__class__.__name__

    if cls_name == "ChartOfAccountImportService":
        if hasattr(instance, "file_parser") and instance.file_parser:
            cls_name = instance.file_parser.__class__.__name__

    if "CSV" in cls_name:
        return "csv"

    elif "XLSX" in cls_name or "Openpyxl" in cls_name:
        return "openpyxlsx"

    elif "Pandas" in cls_name:
        return "pandas"

    return "profiler"


def get_tool_logger(tool_name: str) -> logging.Logger:
    """
    Configures and returns a dedicated logger instance for a specific tool.

    The logger is configured to output to the console (stdout) and to a file named
    '{tool_name}.log', using a simple message format, avoiding timestamps and log levels
    to keep the output clean since the log messages already include contextual emojis and borders.

    Args:
        tool_name (str): The name of the tool (e.g., 'csv', 'pandas', 'openpyxlsx').

    Returns:
        logging.Logger: The configured logger instance.
    """
    logger = logging.getLogger(f"profiler_{tool_name}")
    logger.setLevel(logging.INFO)

    # Avoid adding multiple handlers if the module is reloaded in the same session
    if not logger.handlers:
        base_dir = getattr(settings, "BASE_DIR", os.getcwd())
        log_file_path = os.path.join(base_dir, f"{tool_name}.log")

        console_handler = logging.StreamHandler()
        file_handler = logging.FileHandler(log_file_path, encoding="utf-8")

        formatter = logging.Formatter("%(message)s")
        console_handler.setFormatter(formatter)
        file_handler.setFormatter(formatter)

        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

    return logger


def extract_file_name(*args, **kwargs) -> Optional[str]:
    """
    Attempts to extract the uploaded filename or file path from the function arguments.
    Works for view methods (request.FILES) and service/parser methods (file_path).
    """
    if "file_path" in kwargs:
        return os.path.basename(kwargs["file_path"])

    for arg in args:
        if isinstance(arg, str) and (arg.endswith('.csv') or arg.endswith('.xlsx')):
            return os.path.basename(arg)

    for arg in args:
        if hasattr(arg, 'FILES') and arg.FILES:
            for file in arg.FILES.values():
                return getattr(file, "name", None)

    return None


def log_profile_data(tool_name: str, title: str, func_name: str, data_lines: list, file_name: str = None):
    """
    Outputs profiling data blocks in a standardized, DRY (Don't Repeat Yourself)
    format with decorative ASCII borders.

    Args:
        tool_name (str): The identifier for the tool to log to its own file.
        title (str): The emoji-prefixed title representing the type of profile.
        func_name (str): The name of the function that was profiled.
        data_lines (list of str): A list of strings containing the formatted metric lines to log.
        file_name (str, optional): The name of the file being processed.
    """
    logger = get_tool_logger(tool_name)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logger.info(f"\n{'='*60}")
    logger.info(f"[{timestamp}] {title} - {func_name}")

    if file_name:
        logger.info(f"📄 Arquivo: {file_name}")

    logger.info(f"{'-'*60}")
    for line in data_lines:
        logger.info(line)

    logger.info(f"{'='*60}\n")
