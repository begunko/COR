import uuid
from django.db import models
from django.conf import settings

# ==============================================================================
# TOOLKIT — набор инструментов
# ==============================================================================

class Toolkit(models.Model):
    """
    Набор инструментов, сгруппированных по смыслу.
    Владелец (owner) — ответственный за набор, но НЕ приватный владелец.
    Все наборы видны всем (команда общая).
    Пользователь выбирает, какие наборы ему показывать, через User.tools_config.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # ===== ВЛАДЕЛЕЦ =====
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,  # ← Если пользователь удалён — наборы удаляются
        related_name="toolkits",
        help_text="Кто создал/управляет набором",
    )

    # ===== НАЗВАНИЕ И ИКОНКА =====
    name = models.CharField(
        max_length=200,
        help_text="Название набора: 'Базовые фигуры', 'Каменные блоки'",
    )
    icon = models.CharField(
        max_length=10,
        default="📦",
        help_text="Эмодзи или символ для кнопки набора",
    )
    description = models.TextField(
        blank=True,
        help_text="Описание набора",
    )

    # ===== ИНСТРУМЕНТЫ В НАБОРЕ =====
    tools = models.ManyToManyField(
        Tool,
        blank=True,
        related_name="toolkits",
        help_text="Инструменты, входящие в набор",
    )

    # ===== ПОРЯДОК НА ПАНЕЛИ =====
    order = models.IntegerField(
        default=0,
        help_text="Порядок отображения на панели (меньше = левее/выше)",
    )

    # ===== СТАТУС =====
    is_active = models.BooleanField(
        default=True,
        help_text="Если выключен — набор скрыт у всех",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Набор инструментов"
        verbose_name_plural = "Наборы инструментов"
        ordering = ["order", "name"]

    def __str__(self):
        return f"{self.icon} {self.name}"

    def get_tools_ordered(self):
        """Возвращает инструменты набора в правильном порядке."""
        return self.tools.all().order_by("order", "name")

    @property
    def tools_count(self):
        return self.tools.count()