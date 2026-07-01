import cProfile
import io
import pstats
from functools import wraps

from django.http import HttpResponseBase

from core.utils.logger import extract_file_name, get_tool_name_from_instance, log_profile_data


def profile_cpu(func):
    """
    Decorator that profiles the CPU execution of a given function using cProfile.
    It prints the top 10 execution time bottlenecks to the console.

    Args:
        func (callable): The target function to be profiled.

    Returns:
        callable: The wrapped function containing the profiling logic.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Initialize the Python built-in C profiler
        profiler = cProfile.Profile()
        profiler.enable()

        result = func(*args, **kwargs)

        # Force evaluation of generators to properly profile their execution time,
        # but avoid consuming Django HTTP responses or built-in types.
        if hasattr(result, "__iter__") and not isinstance(result, (list, tuple, dict, str, HttpResponseBase)):
            if type(result).__name__ != "Response":
                try:
                    result = list(result)
                except Exception:
                    pass

        profiler.disable()

        # Capture the profiler output into a string stream instead of printing it directly
        string_stream = io.StringIO()

        # Sort the profiling data by cumulative time spent in the function and its sub-functions
        sort_criteria = pstats.SortKey.CUMULATIVE
        profiler_stats = pstats.Stats(profiler, stream=string_stream).sort_stats(sort_criteria)

        # Only print the top 10 most time-consuming functions to keep the output readable
        profiler_stats.print_stats(10)

        # Extract the formatted text and delegate it to our DRY logger helper
        data_lines = [string_stream.getvalue().strip()]

        if isinstance(result, dict) and "message" in result and "registros importados" in str(result["message"]):
            data_lines.insert(0, f"📈 {result['message']}")

        elif isinstance(result, list):
            data_lines.insert(0, f"📈 Linhas extraídas no Parser: {len(result)}")

        instance = args[0] if args else None
        tool_name = get_tool_name_from_instance(instance)
        file_name = extract_file_name(*args, **kwargs)

        log_profile_data(tool_name, "🔥 [CPU PROFILER]", f"{func.__name__} (Top 10 bottlenecks)", data_lines, file_name=file_name)

        return result

    return wrapper
