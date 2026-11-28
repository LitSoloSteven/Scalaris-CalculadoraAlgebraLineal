"""Copia explícita de valores calculados con confirmación del portapapeles."""
import json
from collections.abc import Callable
from nicegui import ui
from src.frontend.componentes.aplicacion.base.sonido import notificar

from src.frontend.nucleo.textos import textos


def texto_resultado_copiable(resultado: dict) -> str:
    """Devuelve magnitudes ya calculadas en texto tabular, sin interpretar fórmulas."""
    return "\n\n".join(f"{etiqueta}:\n{_texto_valor(resultado[clave])}"
                       for clave, etiqueta in textos.RESULTADO_CAMPOS_COPIABLES
                       if resultado.get(clave) is not None)


def _texto_valor(valor) -> str:
    datos = getattr(valor, "datos", valor)
    if isinstance(datos, dict):
        return _texto_valor(datos.get("datos", datos.get("vector", datos))) if "datos" in datos or "vector" in datos else str(datos)
    if isinstance(datos, list):
        return "\n".join("\t".join(str(celda) for celda in fila) if isinstance(fila, list)
                         else _texto_valor(fila) for fila in datos)
    return str(datos)


async def _ejecutar_copia(boton, generar, contenido_fijo: str, vigente: Callable[[], bool] | None) -> None:
    if boton.is_deleted or (vigente is not None and not vigente()):
        return
    try:
        contenido = texto_resultado_copiable(generar()) if generar else contenido_fijo
        if not contenido:
            return
        copiado = await ui.run_javascript(
            f"(async () => {{ try {{ await navigator.clipboard.writeText({json.dumps(contenido)}); return true; }} catch {{ return false; }} }})()"
        )
    except Exception:
        copiado = False
    if not boton.is_deleted:
        notificar(
            textos.RESULTADO_COPIADO if copiado else textos.RESULTADO_COPIAR_ERROR,
            type="positive" if copiado else "warning",
        )


def renderizar_copia_resultado(
    resultado: dict | Callable[[], dict],
    *,
    vigente: Callable[[], bool] | None = None,
) -> None:
    """Monta un botón para datos fijos o generados al copiar y confirma la escritura."""
    generar = resultado if callable(resultado) else None
    contenido_fijo = "" if generar else texto_resultado_copiable(resultado)
    if not generar and (not contenido_fijo or resultado.get("estado") == "ERROR"):
        return

    boton = ui.button(
        textos.RESULTADO_COPIAR,
        icon="content_copy",
        color=None,
        on_click=lambda: _ejecutar_copia(boton, generar, contenido_fijo, vigente),
    ).classes("boton-discreto").props(f'ripple=false aria-label="{textos.RESULTADO_COPIAR}"')
