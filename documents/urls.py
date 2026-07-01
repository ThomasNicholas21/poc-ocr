from django.urls import path

from .views import (
    AIComparisonReportView,
    AIDownloadReportsView,
    AIHighVolumeReportView,
    AILowVolumeReportView,
    ChartOfAccountImportCSVView,
    ChartOfAccountImportPandasView,
    ChartOfAccountImportXLSXView,
)

urlpatterns = [
    path("import/chart-of-accounts/csv/", ChartOfAccountImportCSVView.as_view(), name="import_chart_of_accounts_csv"),
    path("import/chart-of-accounts/xlsx/", ChartOfAccountImportXLSXView.as_view(), name="import_chart_of_accounts_xlsx"),
    path("import/chart-of-accounts/pandas/", ChartOfAccountImportPandasView.as_view(), name="import_chart_of_accounts_pandas"),
    path("ai/report/download/", AIDownloadReportsView.as_view(), name="ai_report_download"),
    path("ai/report/low-volume/", AILowVolumeReportView.as_view(), name="ai_report_low_volume"),
    path("ai/report/high-volume/", AIHighVolumeReportView.as_view(), name="ai_report_high_volume"),
    path("ai/report/compare/", AIComparisonReportView.as_view(), name="ai_report_compare"),
]
