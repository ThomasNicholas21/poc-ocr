import gc
import time
import tracemalloc
from functools import wraps

from django.http import HttpResponseBase

from core.utils.logger import extract_file_name, get_tool_name_from_instance, log_profile_data


def profile_performance(func):
    """
    Decorator that profiles the memory and time performance of a given function.

    It tracks peak memory usage, retained memory (potential leaks), wall-clock time,
    CPU processing time, and calculates the time spent waiting for I/O operations.

    Args:
        func (callable): The target function to be profiled.

    Returns:
        callable: The wrapped function containing the profiling logic.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Force garbage collection to ensure a clean baseline before measuring memory
        gc.collect()
        tracemalloc.start()

        # Capture the real-world time (Wall-clock) and the actual CPU processing time
        start_wall_time = time.time()
        start_cpu_time = time.process_time()

        result = func(*args, **kwargs)

        # Force evaluation of generators to properly profile their memory and execution time,
        # but avoid consuming Django HTTP responses or built-in types.
        if hasattr(result, "__iter__") and not isinstance(result, (list, tuple, dict, str, HttpResponseBase)):
            if type(result).__name__ != "Response":
                try:
                    result = list(result)
                except Exception:
                    pass

        # current: memory retained after the function finishes (potential memory leak)
        # peak: maximum memory used during the function execution
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        elapsed_wall_time = time.time() - start_wall_time
        elapsed_cpu_time = time.process_time() - start_cpu_time

        # Time spent waiting for I/O operations (e.g., Disk read/write, Database, Network)
        io_time = elapsed_wall_time - elapsed_cpu_time
        io_percentage = (io_time / elapsed_wall_time * 100) if elapsed_wall_time > 0 else 0

        # Convert bytes to Megabytes (MB)
        peak_mb = peak / (1024 * 1024)
        current_mb = current / (1024 * 1024)

        data_lines = [
            f"⏱️  Tempo Total (Relógio): {elapsed_wall_time:.4f}s",
            f"⏱️  Tempo na CPU (Código): {elapsed_cpu_time:.4f}s",
            f"⌛  Tempo em I/O (Espera): {io_time:.4f}s ({io_percentage:.1f}%)",
            f"💾 Pico de Memória RAM: {peak_mb:.2f} MB",
            f"🗑️  Memória Retida (Possível Leak): {current_mb:.2f} MB"
        ]

        if isinstance(result, dict) and "message" in result and "registros importados" in str(result["message"]):
            data_lines.insert(0, f"📈 {result['message']}")

        elif isinstance(result, list):
            data_lines.insert(0, f"📈 Linhas extraídas no Parser: {len(result)}")

        instance = args[0] if args else None
        tool_name = get_tool_name_from_instance(instance)
        file_name = extract_file_name(*args, **kwargs)

        log_profile_data(tool_name, "📊 [PROFILER MEMÓRIA/TEMPO]", func.__name__, data_lines, file_name=file_name)

        return result

    return wrapper
