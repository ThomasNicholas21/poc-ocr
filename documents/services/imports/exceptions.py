from typing import List


class ImportException(Exception):
    """
    Base exception class for all custom errors that occur during the data import process.
    """
    pass


class MissingRequiredHeadersException(ImportException):
    """
    Exception raised when the parsed file does not contain a header row
    with all the strictly required keywords.
    """

    def __init__(self, missing_headers: List[str]):
        """
        Initializes the exception with the list of missing headers.

        Args:
            missing_headers (List[str]): The list of keywords that were expected but not found.
        """
        self.missing_headers = missing_headers
        super().__init__(f"Required headers not found in the spreadsheet: {', '.join(missing_headers)}")


class InvalidFileFormatException(ImportException):
    """
    Exception raised when the file cannot be properly read or processed,
    indicating a malformed structure or an unsupported format.
    """
    pass
