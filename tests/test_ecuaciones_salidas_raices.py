"""Regresiones de capturas vigentes, Glosa, recientes y PDF de raíces."""
import asyncio

from nicegui import ui
import pytest

from src.frontend.componentes.raices.resultados import exportacion_raices
from src.frontend.componentes.exportacion_pdf.montaje.secuencia import preparar_secuencia
from src.frontend.controladores.exportacion_pdf.documento.documento import generar_pdf
from src.frontend.presentacion import tema
from src.frontend.presentacion.recursos_vistas import seleccionar_recursos
from tests.comun_construccion_vistas import construir_pagina
from tests.comun_exportacion_pdf import PORTADA, crear_captura
from tests.test_metodos_cerrados_calculo import captura_ejercicio, montar_vista

_ECUACION = "x^2 = 2"
_RESIDUO = "(x**2)-(2)"


def _capturar_enlaces(monkeypatch) -> list:
    enlaces = []
    monkeypatch.setattr(exportacion_raices, "renderizar_boton_pdf", lambda *datos: enlaces.append(datos))
    return enlaces


@pytest.mark.parametrize("metodo", ("newton", "secante"))
def test_abiertos_conservan_la_ecuacion_y_revocan_pdf_al_editar(monkeypatch, metodo):
    """Prueba original y residuo en el PDF, previa y Glosa antes de revocar el cálculo."""
    enlaces = _capturar_enlaces(monkeypatch)

    async def comprobar(vista, _):
        """Contrasta el contenido documental y su vigencia en la vista abierta."""
        vista.restaurar_captura({"metodo": metodo, "expresion": _ECUACION, "x0": "1", "x1": "2"})
        await vista.previa_formula._tarea
        formulas = [elemento.content for elemento in vista.previa_formula.region.descendants()
                    if isinstance(elemento, ui.html)]
        assert len(formulas) == 1 and r"\begin{gathered}" in formulas[0]
        vista.calcular()
        assert vista.ultimo_resultado["estado"] == "EXITO"
        assert vista.obtener_contexto_ia().entrada["expresion_residual"] == _RESIDUO
        herramienta, resultado, enlace = enlaces[-1]
        assert enlace.vigente(resultado)
        with preparar_secuencia(herramienta, enlace) as temporal:
            etiquetas = [elemento.text for elemento in temporal.descendants() if isinstance(elemento, ui.label)]
            assert _ECUACION in etiquetas and _RESIDUO in etiquetas
        for modificada in ("x^2 = 3", "x^3 = 3"):
            vista.expresion.set_value(modificada)
            assert not enlace.vigente(resultado) and vista.ultimo_resultado is None
            vista.calcular()
            _, resultado, enlace = enlaces[-1]
            assert enlace.vigente(resultado)

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", comprobar))


@pytest.mark.parametrize("metodo", ("biseccion", "regla_falsa"))
def test_cerrados_guardan_la_ecuacion_y_aceptan_capturas_anteriores(monkeypatch, metodo):
    """Ejecuta ambas capturas y restaura un registro que solo guarda la expresión."""
    enlaces = _capturar_enlaces(monkeypatch)

    async def comprobar():
        """Contrasta el resumen exportado y los recientes de la vista cerrada."""
        async with montar_vista(monkeypatch, metodo) as (vista, _):
            captura = captura_ejercicio(_ECUACION, "1", "2", "radianes")
            vista.cargar_captura(captura)
            await vista.resolver()
            assert vista.ultimo_resultado["estado"] == "EXITO"
            assert vista.obtener_contexto_ia().entrada["expresion_residual"] == _RESIDUO
            guardada = vista.acciones._historial[metodo][0]["captura"]
            assert guardada["expresion"] == guardada["expresion_original"] == _ECUACION
            assert guardada["expresion_residual"] == _RESIDUO
            _, resultado, enlace = enlaces[-1]
            assert enlace.entrada_documental()["expresion_residual"] == _RESIDUO
            resumen = next(elemento for elemento in vista.contenedor_resultados.descendants()
                           if elemento._props.get("data-pdf-captura") == "raices-resumen")
            aproximacion = vista.valor_aproximacion if metodo == "regla_falsa" else vista.detalle_resumen
            assert aproximacion in resumen.descendants()
            assert "data-pdf-excluir" in vista.formato.parent_slot.parent._props
            vista.cargar_captura({**captura, "expresion": "x^2-2"})
            assert not enlace.vigente(resultado)
            assert vista.capturar()["expresion"] == "x^2-2"
            await vista.resolver()
            assert vista.ultimo_resultado["estado"] == "EXITO"

    asyncio.run(comprobar())


def test_documento_pdf_genera_las_dos_regiones_con_recursos_de_ambas_vistas():
    """Verifica el generador y el orden de carga del capturador de las dos rutas."""
    capturas = [crear_captura(clave) for clave in ("raices-entrada", "raices-resumen")]
    documento, reducida = generar_pdf("raices", PORTADA, {"estado": "EXITO"}, capturas)
    assert documento.startswith(b"%PDF-") and not reducida
    assert b"Datos Introducidos" in documento and b"Resultado del m" in documento
    for vista in ("metodos_cerrados", "metodos_abiertos"):
        cabecera = seleccionar_recursos(tema._CABECERA_HTML, vista)
        assert cabecera.index("/clon_pdf.js") < cabecera.index("/captura_pdf.js")
