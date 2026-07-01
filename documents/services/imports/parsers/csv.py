import csv
from typing import Dict, Iterator, List

from core.utils import profile_performance

from ..exceptions import InvalidFileFormatException, MissingRequiredHeadersException
from .base import BaseParser


class CSVKeywordParser(BaseParser):
    """
    Parser for CSV files that dynamically finds the header row based on required keywords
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
        Parses a CSV file, automatically detects its encoding, locates the header row
        containing all required keywords, and yields the data row by row.

        Args:
            file_path (str): The absolute or relative path to the CSV file to be parsed.

        Returns:
            Iterator[Dict[str, str]]: An iterator yielding dictionaries where keys are the
                                      required keywords and values are the cell contents.

        Raises:
            MissingRequiredHeadersException: If the file does not contain a row with all
                                             the required keywords.
            InvalidFileFormatException: If the file cannot be read or processed properly.
        """
        file_encoding = "utf-8"

        # Step 1: Detect the correct file encoding by attempting to read the first 8KB
        for encoding in ["utf-8", "iso-8859-1", "cp1252"]:
            try:
                with open(file_path, "r", encoding=encoding) as file:
                    file.read(8192)

                file_encoding = encoding
                break

            except UnicodeDecodeError:
                continue

        try:
            with open(file_path, "r", encoding=file_encoding) as file:
                csv_reader = csv.reader(file)

                column_indices_by_keyword = {}

                # Step 2: Iterate through the rows to find the header row containing all keywords
                for row_values in csv_reader:
                    normalized_row_values = [str(column).lower().strip() for column in row_values]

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
                        break # Header row found, stop searching

                if not column_indices_by_keyword:
                    raise MissingRequiredHeadersException(self.required_keywords)

                # Step 3: Extract the actual data using the discovered column indices
                for row_values in csv_reader:
                    # Skip completely empty rows
                    if not any(row_values):
                        continue

                    try:
                        extracted_row_data = {
                            keyword: row_values[index].strip()
                            for keyword, index in column_indices_by_keyword.items()
                            if index < len(row_values)
                        }

                        # Yield the row only if it contains at least one non-empty value
                        if any(extracted_row_data.values()):
                            yield extracted_row_data

                    except IndexError:
                        # Skip malformed rows that are shorter than the expected index
                        continue

        except Exception as error:
            if isinstance(error, MissingRequiredHeadersException):
                raise

            raise InvalidFileFormatException(f"Error processing the CSV file: {str(error)}")
