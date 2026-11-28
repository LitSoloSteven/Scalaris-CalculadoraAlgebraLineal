"""Controles comunes para confirmar extremos o semillas sin ejecutar un método."""
from collections.abc import Callable
from nicegui import ui
from src.frontend.componentes.aplicacion.base.simbolos import habilitar_simbolos
from src.frontend.controladores.raices.compartido.formato.rango_exploracion_raices import rango_grafica

_ETIQUETAS_INTERVALO = ("Extremo a del borrador", "Extremo b del borrador")


def construir_borrador(
    seleccion,
    instruccion: str,
    al_editar: Callable[[], None],
    etiquetas: tuple[str, ...] = _ETIQUETAS_INTERVALO,
    texto_confirmar: str = "Confirmar intervalo",
) -> None:
    """Monta inicio, campos, estado y acciones usando callbacks de la selección."""
    seleccion.inicio = ui.button("Seleccionar en el gráfico", color=None, on_click=seleccion.iniciar).classes(
        "boton-discreto").props("ripple=false")
    seleccion.region = ui.column().classes("w-full gap-2")
    with seleccion.region:
        seleccion.instruccion = ui.label(instruccion).classes("text-sm texto-secundario")
        seleccion.campos = tuple(
            ui.input(etiqueta).classes("w-full matriz-entrada").props("inputmode=decimal maxlength=64")
            for etiqueta in etiquetas
        )
        seleccion.estado = ui.label().classes("texto-secundario").props("role=status aria-live=polite")
        with ui.row().classes("w-full gap-2"):
            seleccion.boton_confirmar = ui.button(
                texto_confirmar, color=None, on_click=seleccion.confirmar,
            ).classes("boton-principal").props("ripple=false")
            ui.button("Cancelar", color=None, on_click=lambda: seleccion.cancelar(devolver_foco=True)).classes(
                "boton-discreto").props("ripple=false")
    seleccion.region.on("keydown.escape", lambda: seleccion.cancelar(devolver_foco=True))
    for campo in seleccion.campos:
        habilitar_simbolos(campo, "real")
        campo.on_value_change(al_editar)
    seleccion.region.set_visibility(False)


def enfocar_boton_borrador(boton) -> None:
    """Devuelve el foco al botón disparador del borrador mediante su nodo DOM."""
    if boton is not None and not boton.is_deleted:
        boton.client.run_javascript(f"document.getElementById('{boton.html_id}')?.focus()")


def confirmar_borrador(seleccion) -> None:
    """Valida campos, carga extremos y enfoca la captura sin ejecutar ningún método."""
    try:
        inferior, superior = rango_grafica({"x_min": seleccion.campos[0].value, "x_max": seleccion.campos[1].value})
    except ValueError as error:
        seleccion.estado.set_text(str(error))
        return
    seleccion.cancelar()
    seleccion.vista.cargar_captura({"extremo_izquierdo": str(inferior), "extremo_derecho": str(superior)})
    seleccion.vista.inferior.run_method("focus")


def siguiente_extremo(campos: tuple):
    """Devuelve el campo a marcar y reinicia el borrador cuando ya contiene dos extremos."""
    primero, segundo = campos
    if segundo.value:
        primero.set_value("")
        segundo.set_value("")
    return segundo if primero.value else primero
