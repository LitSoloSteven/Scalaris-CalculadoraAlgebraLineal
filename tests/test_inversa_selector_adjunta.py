"""Pruebas del selector de método, historial y límites en Matriz inversa."""
import asyncio
from fractions import Fraction
from unittest.mock import Mock

import pytest
from nicegui import ui

from src.backend.resolutores.operaciones_matrices.determinante import cofactores
from src.frontend.componentes.aplicacion.controles.selector_opciones import SelectorOpciones
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    CODIGO_DIMENSION_EXCEDIDA,
    CODIGO_PRESUPUESTO_EXCEDIDO,
    METODO_ADJUNTA,
    METODO_GAUSS_JORDAN,
)
from src.frontend.controladores.compartido.sesion.sesion_matricial import describir_registro
from src.frontend.navegacion import herramienta_por_identificador
from tests.comun_construccion_vistas import construir_pagina
from tests.comun_transferencia_matriz import activar_boton


def _etiquetas_resultados(vista) -> list[str]:
    return [el.text for el in vista.contenedor_resultados.descendants() if isinstance(el, ui.label)]


def _botones_resultados(vista) -> list[ui.button]:
    return [el for el in vista.contenedor_resultados.descendants() if isinstance(el, ui.button)]


def test_descriptor_y_selector_de_metodos_en_inversa(monkeypatch):
    """El catálogo y la vista montan el selector con Gauss-Jordan predeterminado."""
    assert herramienta_por_identificador("inversa").descriptor == "Gauss-Jordan y matriz adjunta"

    async def comprobar(vista, cliente):
        """Comprueba opciones, accesibilidad, regiones y cambio sin recalcular."""
        selector = vista.selector_metodo
        assert isinstance(selector, SelectorOpciones)
        assert selector.value == METODO_GAUSS_JORDAN
        assert selector._props["role"] == "radiogroup"
        assert set(selector.botones) == {METODO_GAUSS_JORDAN, METODO_ADJUNTA}
        for clave, boton in selector.botones.items():
            region = next(el for el in cliente.elements.values() if el.html_id == boton._props["aria-controls"])
            assert region._props["role"] == "region"
            assert region.visible is (clave == METODO_GAUSS_JORDAN)

        vista.panel_matriz_cuadrada.cargar_matriz([["1", "2"], ["3", "4"]])
        await vista.calcular(ui.button("Calcular"))
        assert vista.ultimo_resultado["metodo"] == METODO_GAUSS_JORDAN
        reproductor = vista.reproductor_pasos
        detener = Mock(wraps=reproductor.detener)
        reproductor.detener = detener

        selector.set_value(METODO_ADJUNTA)
        assert vista.panel_matriz_cuadrada.obtener_datos_matriz() == [["1", "2"], ["3", "4"]]
        assert vista.ultimo_resultado is None and vista.reproductor_pasos is None
        detener.assert_called_once()
        selector.set_value(METODO_GAUSS_JORDAN)
        assert vista.panel_matriz_cuadrada.obtener_datos_matriz() == [["1", "2"], ["3", "4"]]
        assert vista.ultimo_resultado is None

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


@pytest.mark.parametrize(
    "celdas,det_esperado,inv_esperada",
    [
        ([["1", "2"], ["3", "4"]], Fraction(-2), [[Fraction(-2), Fraction(1)], [Fraction(3, 2), Fraction(-1, 2)]]),
        ([["1/2", "1/3"], ["2/3", "3/4"]], Fraction(11, 72), [[Fraction(54, 11), Fraction(-24, 11)], [Fraction(-48, 11), Fraction(36, 11)]]),
    ],
)
def test_paridad_entre_metodos_en_misma_pantalla(monkeypatch, celdas, det_esperado, inv_esperada):
    """Ambos métodos resuelven en la misma pantalla con resultados exactos coincidentes."""
    async def comprobar(vista, _cliente):
        """Calcula con Gauss-Jordan y luego con Adjunta sobre la misma cuadrícula."""
        vista.panel_matriz_cuadrada.cargar_matriz(celdas)
        await vista.calcular(ui.button("Calcular"))
        res_gj = vista.ultimo_resultado
        assert res_gj["metodo"] == METODO_GAUSS_JORDAN
        assert res_gj["determinante"] == det_esperado
        assert res_gj["inversa"].datos == inv_esperada

        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))
        res_adj = vista.ultimo_resultado
        assert res_adj["metodo"] == METODO_ADJUNTA
        assert res_adj["determinante"] == det_esperado
        assert res_adj["inversa"].datos == inv_esperada

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def test_historial_guarda_metodo_y_restaura_legado_en_gauss_jordan(monkeypatch):
    """El historial conserva el método usado y restaura registros antiguos en Gauss-Jordan."""
    assert describir_registro({"dimension": 2, "estado": "EXITO", "determinante": "2", "metodo": METODO_ADJUNTA}) == {
        "dimensiones": "2×2",
        "estado": "Invertible",
        "clase": "texto-acento",
        "detalle": "det = 2. Método: Adjunta",
    }

    async def comprobar(vista, _cliente):
        """Calcula en Adjunta, restaura tras editar y restaura registro sin método."""
        vista.seleccionar_metodo(METODO_ADJUNTA)
        vista.panel_matriz_cuadrada.cargar_matriz([["2", "0"], ["0", "3"]])
        await vista.calcular(ui.button("Calcular"))
        registro_adj = vista.historial[0]
        assert registro_adj["metodo"] == METODO_ADJUNTA

        vista.seleccionar_metodo(METODO_GAUSS_JORDAN)
        vista.panel_matriz_cuadrada.cargar_matriz([["9"]])
        vista._restaurar_historial(registro_adj)
        assert vista.metodo_actual() == METODO_ADJUNTA
        assert vista.panel_matriz_cuadrada.obtener_datos_matriz() == [["2", "0"], ["0", "3"]]
        assert vista.ultimo_resultado is None

        vista._restaurar_historial({"datos": [["5"]], "dimension": 1, "estado": "EXITO", "determinante": "5"})
        assert vista.metodo_actual() == METODO_GAUSS_JORDAN
        assert vista.panel_matriz_cuadrada.obtener_datos_matriz() == [["5"]]
        assert vista.ultimo_resultado is None

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def test_limite_dimension_nueve_y_presupuesto_ofrecen_gauss_jordan(monkeypatch):
    """Dimensión 9 y presupuesto agotado conservan datos y permiten cambiar a Gauss-Jordan."""
    async def comprobar(vista, _cliente):
        """Prueba límite de dimensión 8, presupuesto agotado y cambio explícito de método."""
        identidad_9 = [["1" if f == c else "0" for c in range(9)] for f in range(9)]
        vista.seleccionar_metodo(METODO_ADJUNTA)
        vista.panel_matriz_cuadrada.cargar_matriz(identidad_9)
        await vista.calcular(ui.button("Calcular"))
        assert vista.ultimo_resultado["codigo"] == CODIGO_DIMENSION_EXCEDIDA
        assert vista.panel_matriz_cuadrada.obtener_datos_matriz() == identidad_9

        boton_cambio = next(b for b in _botones_resultados(vista) if b.text == "Cambiar a Gauss-Jordan")
        activar_boton(boton_cambio)
        assert vista.metodo_actual() == METODO_GAUSS_JORDAN
        assert vista.ultimo_resultado is None
        await vista.calcular(ui.button("Calcular"))
        assert vista.ultimo_resultado["estado"] == "EXITO"
        assert vista.ultimo_resultado["dimension"] == 9

        vista.seleccionar_metodo(METODO_ADJUNTA)
        vista.panel_matriz_cuadrada.cargar_matriz([["1", "2"], ["3", "4"]])
        monkeypatch.setattr(cofactores, "MAXIMO_NODOS_COFACTORES", 3)
        await vista.calcular(ui.button("Calcular"))
        assert vista.ultimo_resultado["codigo"] == CODIGO_PRESUPUESTO_EXCEDIDO
        assert any("presupuesto" in texto.lower() for texto in _etiquetas_resultados(vista))
        boton_cambio = next(b for b in _botones_resultados(vista) if b.text == "Cambiar a Gauss-Jordan")
        activar_boton(boton_cambio)
        assert vista.metodo_actual() == METODO_GAUSS_JORDAN
        assert vista.panel_matriz_cuadrada.obtener_datos_matriz() == [["1", "2"], ["3", "4"]]

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))
