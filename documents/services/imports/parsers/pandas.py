from typing import Dict, Iterator, List

import pandas as pd

from core.utils import profile_performance

from ..exceptions import InvalidFileFormatException, MissingRequiredHeadersException
from .base import BaseParser


class PandasKeywordParser(BaseParser):
    """
    Parser for CSV and XLSX files using the pandas library that dynamically finds the
    header row based on required keywords and extracts the corresponding data.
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
        Parses a file using pandas, locates the header row containing all required
        keywords, and yields the data row by row.

        Args:
            file_path (str): The absolute or relative path to the file to be parsed.

        Returns:
            Iterator[Dict[str, str]]: An iterator yielding dictionaries where keys are the
                                      required keywords and values are the cell contents.

        Raises:
            MissingRequiredHeadersException: If the file does not contain a row with all
                                             the required keywords.
            InvalidFileFormatException: If the file cannot be read or processed properly.
        """
        try:
            # Step 1: Load the file into a pandas DataFrame based on its extension
            if file_path.lower().endswith(".csv"):
                # Handle possible encoding issues similarly to CSV parser
                file_encoding = "utf-8"
                for encoding in ["utf-8", "iso-8859-1", "cp1252"]:
                    try:
                        with open(file_path, "r", encoding=encoding) as file:
                            file.read(8192)

                        file_encoding = encoding
                        break

                    except UnicodeDecodeError:
                        continue

                dataframe = pd.read_csv(file_path, header=None, dtype=str, encoding=file_encoding)

            else:
                # Openpyxl for xlsx is handled by pandas implicitly if installed
                dataframe = pd.read_excel(file_path, header=None, dtype=str)

            header_row_index = None
            column_indices_by_keyword = {}

            # Step 2: Iterate through the rows to find the header row containing all keywords
            for row_index, row_series in dataframe.iterrows():
                normalized_row_values = [
                    str(value).lower().strip() if pd.notna(value) else ""
                    for value in row_series
                ]

                current_row_indices = {}
                all_keywords_found = True

                for keyword in self.required_keywords:
                    if keyword in normalized_row_values:
                        current_row_indices[keyword] = normalized_row_values.index(keyword)

                    else:
                        all_keywords_found = False
                        break

                if all_keywords_found:
                    header_row_index = row_index
                    column_indices_by_keyword = current_row_indices
                    break

            if header_row_index is None:
                raise MissingRequiredHeadersException(self.required_keywords)

            # Step 3: Extract the actual data below the header row using the discovered column indices
            for row_index, row_series in dataframe.iloc[header_row_index+1:].iterrows():
                # Skip completely empty rows
                if row_series.isna().all() or all(str(value).strip() == "" if pd.notna(value) else True for value in row_series):
                    continue

                extracted_row_data = {}
                for keyword, column_index in column_indices_by_keyword.items():
                    if column_index < len(row_series):
                        value = row_series.iloc[column_index]
                        extracted_row_data[keyword] = str(value).strip() if pd.notna(value) else ""

                # Yield the row only if it contains at least one non-empty value
                if any(extracted_row_data.values()):
                    yield extracted_row_data

        except Exception as error:
            if isinstance(error, MissingRequiredHeadersException):
                raise

            raise InvalidFileFormatException(f"Error processing the file with pandas: {str(error)}")
