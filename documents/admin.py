from django.contrib import admin
from tree_queries.admin import TreeAdmin

from .models import (
    CompanyAccountItem,
    CompanyChartOfAccount,
    SystemAccountItem,
    SystemChartOfAccount,
)


@admin.register(SystemChartOfAccount)
class SystemChartOfAccountAdmin(admin.ModelAdmin):
    list_display = ["version", "is_published", "is_active", "created_at", "updated_at"]
    list_filter = ["is_published", "is_active"]
    search_fields = ["version"]


@admin.register(SystemAccountItem)
class SystemAccountItemAdmin(TreeAdmin):
    list_display = ["indented_title", "code", "description", "classification", "is_active", "chart_of_account"]
    list_filter = ["classification", "is_active", "chart_of_account"]
    search_fields = ["code", "description"]


@admin.register(CompanyChartOfAccount)
class CompanyChartOfAccountAdmin(admin.ModelAdmin):
    list_display = ["version", "is_published", "is_active", "created_at", "updated_at"]
    list_filter = ["is_published", "is_active"]
    search_fields = ["version"]


@admin.register(CompanyAccountItem)
class CompanyAccountItemAdmin(TreeAdmin):
    list_display = ["indented_title", "code", "description", "classification", "is_active", "company_chart_of_account", "mapped_to", "status"]
    list_filter = ["classification", "is_active", "status", "company_chart_of_account"]
    search_fields = ["code", "description"]
