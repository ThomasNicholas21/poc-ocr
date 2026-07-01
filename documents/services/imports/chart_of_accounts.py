from collections import defaultdict
from typing import Any, Dict, Optional

from django.db import transaction

from core.utils import profile_db_queries, profile_performance

from .parsers import BaseParser, CSVKeywordParser


class ChartOfAccountImportService:
    """
    Service responsible for orchestrating the import of a Chart of Accounts from a file.
    It utilizes a provided parser to extract data, builds the hierarchical tree of accounts,
    and bulk inserts them into the database efficiently level by level.
    """

    def __init__(self, account_item_model, chart_foreign_key_field: str, file_parser: Optional[BaseParser] = None):
        """
        Initializes the import service with the necessary models and parser.

        Args:
            account_item_model: The Django model class representing an individual account item
                                (e.g., SystemAccountItem).
            chart_foreign_key_field (str): The name of the foreign key field on the account_item_model
                                           that links it to the main Chart of Accounts model.
            file_parser (Optional[BaseParser]): An instance of a parser (CSV, XLSX, Pandas) used to
                                                extract rows. Defaults to CSVKeywordParser if None.
        """
        self.account_item_model = account_item_model
        self.chart_foreign_key_field = chart_foreign_key_field
        self.required_keywords = ["classificação", "descrição de conta"]
        self.file_parser = file_parser or CSVKeywordParser(required_keywords=self.required_keywords)

    @profile_performance
    @profile_db_queries
    def import_chart(self, chart_of_accounts_instance, file_path: str) -> Dict[str, Any]:
        """
        Executes the import process: reads the file, maps the hierarchical structure of accounts,
        groups them by depth level, and performs bulk inserts into the database.

        Args:
            chart_of_accounts_instance: The Django model instance of the Chart of Accounts
                                        to which all these imported items will belong.
            file_path (str): The absolute path to the file to be imported.

        Returns:
            Dict[str, Any]: A dictionary containing the status of the operation and a success message
                            indicating the number of records imported.

        Raises:
            Exception: Any exception raised during parsing or database operations is propagated.
        """
        try:
            extracted_rows_iterator = self.file_parser.parse(file_path)

            account_nodes_by_code = {}

            # Step 1: Load all extracted rows into memory to map the account codes and descriptions
            for row_dictionary in extracted_rows_iterator:
                # The parsers automatically convert the keys to lowercase strings
                account_code = row_dictionary.get("classificação")
                account_description = row_dictionary.get("descrição de conta")

                if not account_code and not account_description:
                    continue

                account_code = str(account_code).strip()
                account_description = str(account_description).strip()

                account_nodes_by_code[account_code] = {
                    "code": account_code,
                    "description": account_description,
                    "parent_code": None,
                    "level": 0
                }

            # Step 2: Discover the hierarchy and determine the "parent_code" for each account
            sorted_account_codes = sorted(account_nodes_by_code.keys())

            # We keep track of which codes act as parents to define their classification later (e.g. Synthetic vs Analytical)
            synthetic_account_codes = set()

            for current_code in sorted_account_codes:
                parent_account_code = None

                if '.' in current_code:
                    # Logic for formats WITH dots (Example: "1.1.2" -> Parent is "1.1")
                    code_parts = current_code.split('.')
                    if len(code_parts) > 1:
                        possible_parent_code = '.'.join(code_parts[:-1])
                        if possible_parent_code in account_nodes_by_code:
                            parent_account_code = possible_parent_code

                else:
                    # Logic for formats WITHOUT dots (Example: "112" -> Parent is "11")
                    # We look for the longest prefix of the current code that already exists in our mapped nodes
                    for index in range(len(current_code) - 1, 0, -1):
                        code_prefix = current_code[:index]
                        if code_prefix in account_nodes_by_code:
                            parent_account_code = code_prefix
                            break

                if parent_account_code:
                    account_nodes_by_code[current_code]["parent_code"] = parent_account_code
                    # The level of the child is the level of the parent + 1
                    account_nodes_by_code[current_code]["level"] = account_nodes_by_code[parent_account_code]["level"] + 1
                    synthetic_account_codes.add(parent_account_code)

            # Step 3: Group accounts by their hierarchical levels for sequential database insertion
            # Level 0 (Roots) -> Level 1 -> Level 2 ...
            nodes_grouped_by_level = defaultdict(list)
            for node_data in account_nodes_by_code.values():
                nodes_grouped_by_level[node_data["level"]].append(node_data)

            # Step 4: Save the grouped accounts to the database using bulk_create per level

            total_imported_records = 0
            with transaction.atomic():
                saved_database_instances_by_code = {}

                for current_level in sorted(nodes_grouped_by_level.keys()):
                    account_instances_to_create = []

                    for node_data in nodes_grouped_by_level[current_level]:
                        # Retrieve the previously saved parent Python object from the dictionary
                        parent_instance = saved_database_instances_by_code.get(
                            node_data["parent_code"]) if node_data["parent_code"] else None

                        # Since AccountClassificationChoices only accepts 'ativo' or 'passivo',
                        # we use a basic heuristic: accounts starting with 1 = Ativo, 2 = Passivo.
                        # (Adjust this logic according to the accounting needs of your company)
                        code_first_digit = str(
                            node_data["code"]).strip()[0] if str(node_data["code"]
                        ).strip() else "1"

                        account_nature = "passivo" if code_first_digit == "2" else "ativo"

                        # Dynamically build the kwargs for the model instantiation
                        model_kwargs = {
                            "code": node_data["code"],
                            "description": node_data["description"],
                            "classification": account_nature,
                            "parent": parent_instance,
                            self.chart_foreign_key_field: chart_of_accounts_instance, # Link to the provided Chart of Accounts
                        }

                        # Create the instance (without saving it to the DB yet) by mapping the model fields
                        unsaved_instance = self.account_item_model(**model_kwargs)
                        account_instances_to_create.append(unsaved_instance)

                    if account_instances_to_create:
                        # Save all accounts of this specific hierarchical level in a single query
                        self.account_item_model.objects.bulk_create(account_instances_to_create)
                        total_imported_records += len(account_instances_to_create)

                        # IMPORTANT: In some databases (like SQLite and MySQL), bulk_create
                        # does not return the IDs of the newly created records. So we must query them
                        # back from the database to link the child accounts of the next level to them.
                        codes_created_in_this_level = [
                            node["code"] for node in nodes_grouped_by_level[current_level]
                        ]

                        filter_kwargs = {
                            "code__in": codes_created_in_this_level,
                            self.chart_foreign_key_field: chart_of_accounts_instance
                        }
                        freshly_saved_instances = self.account_item_model.objects.filter(**filter_kwargs)

                        # Store the updated instances (now containing their DB Primary Keys) in memory
                        for instance in freshly_saved_instances:
                            saved_database_instances_by_code[instance.code] = instance

            return {
                "status": "success",
                "message": f"{total_imported_records} registros importados com sucesso."
            }

        except Exception as error:
            # Handle/log the error properly and raise it to the presentation layer (views/API)
            raise error
