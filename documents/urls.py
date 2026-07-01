from django.urls import path

from .views import (
    ChartOfAccountImportCSVView,
    ChartOfAccountImportPandasView,
    ChartOfAccountImportXLSXView,
)

urlpatterns = [
    path("import/chart-of-accounts/csv/", ChartOfAccountImportCSVView.as_view(), name="import_chart_of_accounts_csv"),
    path("import/chart-of-accounts/xlsx/", ChartOfAccountImportXLSXView.as_view(), name="import_chart_of_accounts_xlsx"),
    path("import/chart-of-accounts/pandas/", ChartOfAccountImportPandasView.as_view(), name="import_chart_of_accounts_pandas"),
]
