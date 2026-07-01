import time
from functools import wraps

from django.db import connection, reset_queries

from core.utils.logger import extract_file_name, get_tool_name_from_instance, log_profile_data


def profile_db_queries(func):
    """
    Decorator that measures the total number of database queries and the execution time
    spent on them by the decorated function.

    Note:
        This decorator relies on Django's connection.queries, which only tracks
        queries in memory when `DEBUG=True` in the Django settings.

    Args:
        func (callable): The target function to be profiled.

    Returns:
        callable: The wrapped function containing the profiling logic.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Clears the query log before execution to ensure we only measure this function
        reset_queries()

        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()

        # Retrieve the logged queries from the current database connection
        queries = connection.queries
        num_queries = len(queries)

        # Django stores query execution times as strings, so they must be converted to float
        total_query_time = sum(float(q["time"]) for q in queries)

        data_lines = [
            f"🔄 Total de Queries Executadas: {num_queries}",
            f"⏱️  Tempo total aguardando BD: {total_query_time:.4f}s",
            f"⏱️  Tempo total da função: {(end_time - start_time):.4f}s"
        ]

        if isinstance(result, dict) and "message" in result and "registros importados" in str(result["message"]):
            data_lines.insert(0, f"📈 {result['message']}")

        elif isinstance(result, list):
            data_lines.insert(0, f"📈 Linhas extraídas no Parser: {len(result)}")

        instance = args[0] if args else None
        tool_name = get_tool_name_from_instance(instance)
        file_name = extract_file_name(*args, **kwargs)

        log_profile_data(tool_name, "🗄️  Análise de Banco de Dados", func.__name__, data_lines, file_name=file_name)

        return result

    return wrapper
