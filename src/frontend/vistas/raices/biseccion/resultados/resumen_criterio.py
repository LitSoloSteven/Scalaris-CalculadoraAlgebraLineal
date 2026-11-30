"""Resumen centrado en el estado, con formato visual independiente del cálculo."""
from collections.abc import Callable

from nicegui import ui

from src.backend.resolutores.raices.biseccion.contratos.contrato_biseccion import D_MAXIMO
from src.frontend.componentes.resultados.acciones.copia_resultado import renderizar_copia_resultado
from src.frontend.componentes.raices.resultados.precision_presentacion import leer_precision_presentacion
from src.frontend.controladores.raices.biseccion.captura.catalogo_criterios import DECIMALES_PRESENTACION_DEFECTO
from src.frontend.controladores.raices.biseccion.presentacion.presentacion import motivo
from src.frontend.controladores.raices.biseccion.presentacion.presentacion_criterio import (
    aproximacion_presentada, avisos_resumen, datos_copia_biseccion, etiqueta_aproximacion, metricas_principales,
    metricas_resumen, titulo_estado,
)
from src.frontend.controladores.raices.biseccion.salidas.salidas_biseccion import texto_copia_biseccion
from src.frontend.vistas.raices.biseccion.procedimiento.avisos_diagnostico import mostrar_avisos_diagnostico
from src.frontend.vistas.raices.biseccion.exploracion.continuidad_intervalo import mostrar_informe
from src.frontend.vistas.raices.biseccion.base.movimiento import animar_entrada


def mostrar_resumen(vista, respuesta: dict, examen: ui.switch | None = None, *,
                    puntero: bool = False, candidato: str | None = None) -> None:
    """Monta estado y magnitudes, con un control de formato que no invalida el resultado."""
    with ui.column().classes("panel-tarjeta p-6 w-full gap-3") as resumen:
        with ui.row().classes("items-center gap-2"):
            ui.icon("check_circle" if respuesta["estado"] == "EXITO" else "info").props("aria-hidden=true")
            ui.label(titulo_estado(respuesta)).classes("text-xl font-bold texto-principal").props("role=status aria-live=polite")
        hay_aproximacion = respuesta.get("aproximacion") is not None
        if hay_aproximacion:
            _montar_formato(vista, respuesta)
        else:
            ui.label(respuesta["mensaje"]).classes("texto-advertencia").props("role=alert")
            _mostrar_metricas(metricas_principales(respuesta))
        _mostrar_condiciones(respuesta)
        informe = respuesta.get("informe_continuidad")
        if informe is not None:
            mostrar_informe(informe)
        for aviso in avisos_resumen(respuesta):
            ui.label(aviso).classes("text-sm texto-advertencia").props("role=status aria-live=polite")
        mostrar_avisos_diagnostico(vista, respuesta)
        actualizar_copia = _montar_copia(vista, respuesta, examen, candidato)
        if hay_aproximacion:
            vista.formato.on_value_change(lambda: _actualizar_formato(vista, respuesta, actualizar_copia))
    animar_entrada(resumen, puntero)


def _montar_formato(vista, respuesta: dict) -> None:
    precision = getattr(vista, "_precision_visual", DECIMALES_PRESENTACION_DEFECTO)
    vista.detalle_resumen = ui.column().classes("w-full gap-3")
    with vista.detalle_resumen:
        _mostrar_detalle(respuesta, precision)
    with ui.element("div").classes("w-full").props("data-pdf-excluir"):
        vista.formato = ui.number("Decimales de presentación", value=precision, min=0,
                                  max=D_MAXIMO, step=1).classes("w-full matriz-entrada")
        vista.error_formato = ui.label().classes("text-sm texto-advertencia").props("role=alert")


def _montar_copia(vista, respuesta: dict, examen: ui.switch | None, candidato: str | None) -> Callable[[], None]:
    contenedor = ui.column().classes("w-full").props("data-pdf-excluir")

    def _generar() -> dict:
        precision = getattr(vista, "_precision_visual", DECIMALES_PRESENTACION_DEFECTO)
        modo_activo = examen is not None and examen.value
        texto = texto_copia_biseccion(respuesta, precision, modo_activo)
        if candidato is not None:
            texto = f"{candidato}\n{texto}"
        return datos_copia_biseccion(respuesta["estado"], texto, examen=modo_activo, lote=candidato is not None)

    def _actualizar() -> None:
        if contenedor.is_deleted:
            return
        contenedor.clear()
        with contenedor:
            renderizar_copia_resultado(_generar)

    _actualizar()
    if examen is not None:
        examen.on_value_change(_actualizar)
    return _actualizar


def _mostrar_detalle(respuesta: dict, precision: int) -> None:
    provisional = respuesta["estado"] != "EXITO"
    ui.label(etiqueta_aproximacion(respuesta)).classes("texto-secundario")
    ui.label(aproximacion_presentada(respuesta, precision)).classes("biseccion-aproximacion texto-principal")
    ui.label(motivo(respuesta)).classes("texto-advertencia" if provisional else "texto-acento")
    _mostrar_metricas(metricas_principales(respuesta))
    ui.label("El formato no determina la parada. La tabla conserva hasta 17 cifras; "
             "el residuo no es una cota del error en x.").classes("text-sm texto-secundario")


def _mostrar_condiciones(respuesta: dict) -> None:
    omitidas = {"Intervalo final [a, b]", "Residuo |f(c)|", "Iteraciones"}
    _mostrar_metricas(tuple((etiqueta, valor) for etiqueta, valor in metricas_resumen(respuesta) if etiqueta not in omitidas))


def _mostrar_metricas(metricas: tuple) -> None:
    with ui.element("div").classes("biseccion-metricas"):
        for etiqueta, valor in metricas:
            with ui.column().classes("gap-1 min-w-0"):
                ui.label(etiqueta).classes("text-sm texto-secundario")
                ui.label(valor).classes("biseccion-numero texto-principal")


def _actualizar_formato(vista, respuesta: dict, actualizar_copia: Callable[[], None]) -> None:
    if vista.detalle_resumen.is_deleted or vista.ultimo_resultado is not respuesta:
        return
    precision = leer_precision_presentacion(vista.formato, vista.error_formato)
    if precision is None:
        return
    vista._precision_visual = precision
    vista.detalle_resumen.clear()
    with vista.detalle_resumen:
        _mostrar_detalle(respuesta, precision)
    actualizar_copia()
