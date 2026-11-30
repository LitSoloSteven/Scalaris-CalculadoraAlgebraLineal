"""Resumen y copia del resultado vigente, con precisión exclusivamente visual."""
from nicegui import ui

from src.backend.resolutores.raices.compartido.limites_raices import D_MAXIMO
from src.frontend.componentes.resultados.acciones.copia_resultado import renderizar_copia_resultado
from src.frontend.componentes.raices.resultados.precision_presentacion import leer_precision_presentacion
from src.frontend.controladores.raices.regla_falsa.presentacion.diagnostico import detalles_diagnostico
from src.frontend.controladores.raices.regla_falsa.presentacion.presentacion import (
    aproximacion_presentada, avisos_resumen,
)
from src.frontend.controladores.raices.regla_falsa.procedimiento.salidas_regla_falsa import (
    datos_copia_regla_falsa, datos_copia_examen_regla_falsa, datos_copia_configurada,
)
from src.frontend.controladores.raices.regla_falsa.presentacion.presentacion_ampliada import etiqueta_configurada, metricas_configuradas, titulo_configurado
from .modo_examen import crear_interruptor_examen


def mostrar_resultado(vista, respuesta: dict, ampliado: dict | None = None, *,
                      candidato: str | None = None, contenedor=None) -> None:
    """Presenta el sobre mediante texto escapado y conserva el estado real del motor."""
    with contenedor if contenedor is not None else vista.contenedor_resultados:
        ui.label(titulo_configurado(respuesta, ampliado)).classes("text-xl font-bold texto-principal").props(
            "role=heading aria-level=3")
        ui.label(etiqueta_configurada(respuesta, ampliado)).classes("texto-secundario")
        if respuesta["aproximacion"] is not None:
            _montar_formato(vista, respuesta)
        ui.label(respuesta["mensaje"]).classes(
            "texto-acento" if respuesta["estado"] == "EXITO" else "texto-advertencia"
        ).props("role=status aria-live=polite" if respuesta["estado"] == "EXITO" else "role=alert")
        _mostrar_datos(metricas_configuradas(respuesta, ampliado))
        for aviso in avisos_resumen(respuesta):
            ui.label(aviso).classes("text-sm texto-advertencia")
        with ui.element("details").classes("regla-falsa-desplegable").props("data-pdf-excluir"):
            with ui.element("summary"):
                ui.label("Diagnóstico del cálculo")
            _mostrar_datos(detalles_diagnostico(respuesta))
        vista.interruptor_examen = crear_interruptor_examen(vista).props("data-pdf-excluir")
        if candidato is None:
            candidato = getattr(getattr(vista, "resolucion_multiple", None), "activo", None)
        with ui.column().classes("w-full").props("data-pdf-excluir"):
            renderizar_copia_resultado(lambda: _copia_visible(vista, respuesta, ampliado, candidato))


def _copia_visible(vista, respuesta: dict, ampliado: dict | None, candidato: str | None = None) -> dict:
    if ampliado is not None:
        datos = datos_copia_configurada(respuesta, ampliado, vista._precision_visual, vista.modo_examen)
    else:
        funcion = datos_copia_examen_regla_falsa if vista.modo_examen else datos_copia_regla_falsa
        datos = funcion(respuesta, vista._precision_visual)
    return {campo: f"{candidato}\n{valor}" for campo, valor in datos.items()} if candidato else datos


def _montar_formato(vista, respuesta: dict) -> None:
    vista.valor_aproximacion = ui.label(aproximacion_presentada(respuesta, vista._precision_visual)).classes(
        "regla-falsa-numero regla-falsa-aproximacion texto-principal")
    with ui.element("div").classes("w-full").props("data-pdf-excluir"):
        vista.formato = ui.number("Decimales de presentación", value=vista._precision_visual, min=0,
                                  max=D_MAXIMO, step=1).classes("w-full matriz-entrada")
        vista.error_formato = ui.label().classes("text-sm texto-advertencia").props("role=alert")
        ui.label("El formato cambia las cifras visibles; las iteraciones usan los valores internos.").classes(
            "text-sm texto-secundario")
    vista.formato.on_value_change(lambda: _actualizar_formato(vista, respuesta))


def _actualizar_formato(vista, respuesta: dict) -> None:
    if vista.ultimo_resultado is not respuesta or vista.valor_aproximacion.is_deleted:
        return
    precision = leer_precision_presentacion(vista.formato, vista.error_formato)
    if precision is None:
        return
    vista._precision_visual = precision
    vista.valor_aproximacion.set_text(aproximacion_presentada(respuesta, precision))


def _mostrar_datos(datos: tuple) -> None:
    with ui.element("dl").classes("regla-falsa-metricas"):
        for etiqueta, valor in datos:
            with ui.element("dt"):
                ui.label(etiqueta).classes("text-sm texto-secundario")
            with ui.element("dd"):
                ui.label(valor).classes("regla-falsa-numero texto-principal")
