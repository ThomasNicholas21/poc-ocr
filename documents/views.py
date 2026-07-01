import io
import os
import zipfile

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from core.utils import profile_db_queries, profile_performance
from documents.models import SystemAccountItem, SystemChartOfAccount

from .services.imports.chart_of_accounts import ChartOfAccountImportService
from .services.imports.parsers import (
    CSVKeywordParser,
    PandasKeywordParser,
    XLSXKeywordParser,
)
from .services.reports.ai import AIPerformanceReportService


class AIDownloadReportsView(APIView):
    """
    Endpoint to download all generated AI reports as a ZIP file.
    """
    def get(self, request, *args, **kwargs):
        base_dir = getattr(settings, "BASE_DIR", os.getcwd())
        reports_dir = os.path.join(base_dir, "ai_reports")

        if not os.path.exists(reports_dir) or not os.listdir(reports_dir):
            return Response(
                {"error": "Nenhum relatório gerado ainda. Execute os endpoints de relatório primeiro."}, 
                status=status.HTTP_404_NOT_FOUND
            )

        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for root, _, files in os.walk(reports_dir):
                for file in files:
                    if file.endswith(".md"):
                        file_path = os.path.join(root, file)
                        zip_file.write(file_path, arcname=file)

        response = HttpResponse(zip_buffer.getvalue(), content_type="application/zip")
        response["Content-Disposition"] = 'attachment; filename="ai_reports.zip"'
        return response


class AILowVolumeReportView(APIView):
    """
    Endpoint to trigger the Low Volume AI Performance Report generation.
    """
    def get(self, request, *args, **kwargs):
        service = AIPerformanceReportService()
        result = service.generate_volume_report("low")
        if result.get("status") in ["success", "skipped"]:
            return Response(result, status=status.HTTP_200_OK)

        return Response(result, status=status.HTTP_400_BAD_REQUEST)


class AIHighVolumeReportView(APIView):
    """
    Endpoint to trigger the High Volume AI Performance Report generation.
    """
    def get(self, request, *args, **kwargs):
        service = AIPerformanceReportService()
        result = service.generate_volume_report("high")
        if result.get("status") in ["success", "skipped"]:
            return Response(result, status=status.HTTP_200_OK)

        return Response(result, status=status.HTTP_400_BAD_REQUEST)


class AIComparisonReportView(APIView):
    """
    Endpoint to trigger the final Comparison Report generation (Reduce step).
    Reads the low and high volume reports to generate the architectural verdict.
    """
    def get(self, request, *args, **kwargs):
        service = AIPerformanceReportService()
        result = service.generate_comparison_report()
        if result.get("status") == "success":
            return Response(result, status=status.HTTP_200_OK)

        return Response(result, status=status.HTTP_400_BAD_REQUEST)


class BaseChartOfAccountImportView(APIView):
    """
    Base API View to receive a spreadsheet via form-data and delegate its processing
    to the chart of accounts import service.

    Subclasses must implement the `get_file_parser` method to define which parser
    strategy will be used to extract data from the uploaded file.
    """
    parser_classes = (MultiPartParser, FormParser)

    def get_file_parser(self):
        """
        Instantiates and returns the specific parser to be used for reading the uploaded file.

        Raises:
            NotImplementedError: If the subclass fails to implement this method.
        """
        raise NotImplementedError("Subclasses must implement the get_file_parser method.")

    @profile_performance
    @profile_db_queries
    def post(self, request, *args, **kwargs):
        """
        Handles the POST request containing the uploaded file, saves it temporarily,
        and orchestrates the creation of a new Chart of Accounts using the injected parser.

        Args:
            request: The HTTP request containing the uploaded file in 'file' key.

        Returns:
            Response: A DRF Response containing the result of the import operation
                      or an error message in case of failure.
        """
        uploaded_file = request.FILES.get('file')

        if not uploaded_file:
            return Response(
                {
                    "error": (
                        "No file was uploaded. Please make sure to send "
                        "it via form-data using the 'file' key."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Saving the file temporarily to disk because our performant parsers
        # rely on built-in open(file_path) which requires a physical path.
        file_storage = FileSystemStorage()
        saved_filename = file_storage.save(uploaded_file.name, uploaded_file)
        temporary_file_path = file_storage.path(saved_filename)

        try:
            file_parser = self.get_file_parser()

            # Create a new blank System Chart of Accounts.
            # The sequential version number will be automatically generated by the model's save() method.
            chart_of_accounts_instance = SystemChartOfAccount.objects.create()

            # Instantiate the orchestrator service, injecting the item model, the foreign key field, and the parser.
            import_service = ChartOfAccountImportService(
                account_item_model=SystemAccountItem,
                chart_foreign_key_field="chart_of_account",
                file_parser=file_parser
            )

            import_result = import_service.import_chart(
                chart_of_accounts_instance=chart_of_accounts_instance,
                file_path=temporary_file_path
            )

            return Response(import_result, status=status.HTTP_200_OK)

        except Exception as error:
            return Response({"error": str(error)}, status=status.HTTP_400_BAD_REQUEST)

        finally:
            # Ensure the temporary file is deleted regardless of success or failure during parsing
            if os.path.exists(temporary_file_path):
                os.remove(temporary_file_path)


class ChartOfAccountImportCSVView(BaseChartOfAccountImportView):
    """
    Endpoint designed to test the Chart of Accounts import process using the CSV parser.
    """
    def get_file_parser(self):
        """
        Returns an instance of CSVKeywordParser configured with the required headers.
        """
        required_keywords = ["classificação", "descrição de conta"]
        return CSVKeywordParser(required_keywords=required_keywords)


class ChartOfAccountImportXLSXView(BaseChartOfAccountImportView):
    """
    Endpoint designed to test the Chart of Accounts import process using the XLSX (openpyxl) parser.
    """
    def get_file_parser(self):
        """
        Returns an instance of XLSXKeywordParser configured with the required headers.
        """
        required_keywords = ["classificação", "descrição de conta"]
        return XLSXKeywordParser(required_keywords=required_keywords)


class ChartOfAccountImportPandasView(BaseChartOfAccountImportView):
    """
    Endpoint designed to test the Chart of Accounts import process using the Pandas parser.
    """
    def get_file_parser(self):
        """
        Returns an instance of PandasKeywordParser configured with the required headers.
        """
        required_keywords = ["classificação", "descrição de conta"]
        return PandasKeywordParser(required_keywords=required_keywords)
