"""Alcance de una aproximación obtenida para una ecuación."""
from nicegui import ui


def mostrar_alcance_ecuacion(resultado: dict) -> None:
    """Aclara qué certifica el cálculo cuando se presenta una raíz aproximada."""
    entrada = resultado.get("entrada") or {}
    if resultado.get("estado") == "EXITO" and "=" in entrada.get("expresion", ""):
        ui.label("El método aproxima un cero del residuo. La traza no determina cuántas soluciones tiene la ecuación.").classes(
            "text-sm texto-secundario")
