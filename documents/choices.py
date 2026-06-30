from django.db import models


class ChartStatusChoices(models.TextChoices):
    IN_PROGRESS = "IN_PROGRESS", "Em Andamento"
    COMPLETED = "COMPLETED", "Concluído"


class AccountItemChoices(models.TextChoices):
    PENDING = "PENDING", "Pendente"
    MAPPED = "MAPPED", "Mapeado"

class AccountClassificationChoices(models.TextChoices):
    ASSET = "ativo", "Ativo"
    LIABILITY = "passivo", "Passivo"
