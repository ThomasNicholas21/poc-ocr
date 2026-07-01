from typing import Dict, Iterator, List

import openpyxl

from core.utils import profile_performance

from ..exceptions import InvalidFileFormatException, MissingRequiredHeadersException
from .base import BaseParser


class XLSXKeywordParser(BaseParser):
    """
    Parser for XLSX files (Excel) that dynamically finds the header row based on required keywords
    and extracts the corresponding data from the subsequent rows.
    """

    def __init__(self, required_keywords: List[str]):
        """
        Initializes the parser with the expected keywords.

        Args:
            required_keywords (List[str]): A list of column names or keywords that must
                                           be present in the header row to identify it.
        """
        self.required_keywords = [keyword.lower().strip() for keyword in required_keywords]

    @profile_performance
    def parse(self, file_path: str) -> Iterator[Dict[str, str]]:
        """
        Parses an XLSX file using openpyxl in read-only and data-only modes, locates the
        header row containing all required keywords, and yields the data row by row.

        Args:
            file_path (str): The absolute or relative path to the XLSX file to be parsed.

        Returns:
            Iterator[Dict[str, str]]: An iterator yielding dictionaries where keys are the
                                      required keywords and values are the cell contents.

        Raises:
            MissingRequiredHeadersException: If the file does not contain a row with all
                                             the required keywords.
            InvalidFileFormatException: If the file cannot be read or processed properly.
        """
        try:
            # Step 1: Load the workbook efficiently
            # read_only=True minimizes RAM usage and improves parsing speed
            # data_only=True ensures we extract the evaluated cell value instead of the raw formula
            workbook = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            worksheet = workbook.active

            column_indices_by_keyword = {}
            rows_iterator = worksheet.iter_rows(values_only=True)

            # Step 2: Iterate through the rows to find the header row containing all keywords
            for row_values in rows_iterator:
                # Skip completely empty rows
                if not any(row_values):
                    continue

                normalized_row_values = [str(column).lower().strip() if column is not None else "" for column in row_values]

                current_row_indices = {}
                all_keywords_found = True

                for keyword in self.required_keywords:
                    if keyword in normalized_row_values:
                        current_row_indices[keyword] = normalized_row_values.index(keyword)

                    else:
                        all_keywords_found = False
                        break

                if all_keywords_found:
                    column_indices_by_keyword = current_row_indices
                    break

            if not column_indices_by_keyword:
                workbook.close()
                raise MissingRequiredHeadersException(self.required_keywords)

            # Step 3: Extract the actual data using the discovered column indices as a generator
            for row_values in rows_iterator:
                # Skip completely empty rows
                if not any(row_values):
                    continue

                extracted_row_data = {
                    keyword: str(row_values[index]).strip() if row_values[index] is not None else ""
                    for keyword, index in column_indices_by_keyword.items()
                    if index < len(row_values)
                }

                # Yield the row only if it contains at least one non-empty value
                if any(extracted_row_data.values()):
                    yield extracted_row_data

            workbook.close()

        except Exception as error:
            if isinstance(error, MissingRequiredHeadersException):
                raise
            raise InvalidFileFormatException(f"Error processing the XLSX file: {str(error)}")