from django.db import models
from tree_queries.models import TreeNode

from .choices import (
    AccountClassificationChoices,
    AccountItemChoices,
)


class AbstractChartOfAccount(models.Model):
    version = models.IntegerField(
        "Versão",
        unique=True,
        editable=False,
    )
    is_published = models.BooleanField(
        "Está publicado?",
        default=False,
    )
    is_active = models.BooleanField(
        "Ativo",
        default=False,
    )
    created_at = models.DateTimeField(
        "Criado em",
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        "Atualizado em",
        auto_now=True
    )

    class Meta:
        abstract = True
        ordering = ["-id"]

    def save(self, *args, **kwargs):
        if self.version is None:
            # Pega o maior valor de versão existente para esta classe específica
            max_version = self.__class__.objects.aggregate(models.Max('version'))['version__max']
            self.version = (max_version or 0) + 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f"version {self.version} PK - {self.pk}"


class AbstractAccountItem(TreeNode):
    code = models.CharField(
        "Código",
        max_length=12,
    )
    description = models.CharField(
        "Descrição",
        max_length=128,
    )
    classification = models.CharField(
        "Classificação",
        max_length=20,
        choices=AccountClassificationChoices.choices,
        default=AccountClassificationChoices.ASSET,
    )
    is_active = models.BooleanField(
        "Ativo",
        default=True,
    )
    created_at = models.DateTimeField(
        "Criado em",
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        "Atualizado em",
        auto_now=True,
    )

    class Meta:
        abstract = True
        ordering = ["code"]

    @property
    def status(self):
        return "Ativo" if self.is_active else "Inativo"

    def __str__(self):
        return f"{self.code} - {self.description}"


class SystemChartOfAccount(AbstractChartOfAccount):
    class Meta(AbstractChartOfAccount.Meta):
        verbose_name = "Plano de Contas do Sistema"
        verbose_name_plural = "Planos de Contas do Sistema"


class SystemAccountItem(AbstractAccountItem):
    chart_of_account = models.ForeignKey(
        SystemChartOfAccount,
        on_delete=models.CASCADE,
        verbose_name="Plano de Conta",
        related_name="accounts",
    )

    class Meta:
        verbose_name = "Conta do Sistema"
        verbose_name_plural = "Contas do Sistema"
        constraints = [
            models.UniqueConstraint(
                fields=["code", "chart_of_account"],
                name="unique_code_per_chart_of_account"
            )
        ]

    def __str__(self):
        return f"{self.code} - Plano {self.chart_of_account.version}"


class CompanyChartOfAccount(AbstractChartOfAccount):
    class Meta(AbstractChartOfAccount.Meta):
        verbose_name = "Plano de Contas da Empresa"
        verbose_name_plural = "Planos de Contas da Empresa"


class CompanyAccountItem(AbstractAccountItem):
    company_chart_of_account = models.ForeignKey(
        CompanyChartOfAccount,
        on_delete=models.CASCADE,
        verbose_name="Plano de Contas da Empresa",
        related_name="accounts",
    )
    mapped_to = models.ForeignKey(
        SystemAccountItem,
        on_delete=models.RESTRICT,
        verbose_name="Conta Padrão Valor (DE-PARA)",
        related_name="mapped_company_accounts",
        blank=True,
        null=True,
    )
    status = models.CharField(
        "Status do De-Para",
        max_length=16,
        choices=AccountItemChoices.choices,
        default=AccountItemChoices.PENDING,
    )

    class Meta:
        verbose_name = "Conta da Empresa"
        verbose_name_plural = "Contas da Empresa"
        constraints = [
            models.UniqueConstraint(
                fields=["code", "company_chart_of_account"],
                name="unique_code_per_company_chart",
            )
        ]

    def __str__(self):
        return f"{self.code} - Plano Empresa {self.company_chart_of_account_id}"
