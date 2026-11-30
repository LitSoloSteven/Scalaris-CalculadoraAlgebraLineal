"""Recorridos de demostración por la ruta real con captura, motor y resultado."""
import asyncio

import pytest

from tests.comun_construccion_vistas import VISTAS_RUTAS, construir_pagina


@pytest.fixture(autouse=True)
def registrar_vista_subespacios(monkeypatch):
    """Habilita el constructor real de la herramienta en la ruta de prueba."""
    monkeypatch.setitem(VISTAS_RUTAS, "espacios_subespacios", (
        "algebra.operaciones_vectores.vista_espacios_subespacios", "VistaEspaciosSubespacios",
    ))


@pytest.mark.parametrize(("vectores", "indices_pivote", "paso_base"), [
    (
        (("1", "2", "3"), ("2", "4", "6"), ("0", "1", "1")),
        (0, 2),
        "Lectura de la base en las columnas originales",
    ),
    ((("0", "0", "0"), ("0", "0", "0")), (), "Base vacía del subespacio cero"),
])
def test_demostracion_generadores(monkeypatch, vectores, indices_pivote, paso_base):
    """Comprueba dimensión, columnas originales y procedimiento desde la vista."""
    async def _comprobar(vista, _cliente):
        assert vista.esta_completamente_vacio()
        captura = {f"v_{indice}": list(vector) for indice, vector in enumerate(vectores, 1)}
        vista.captura_generadores.cargar_generadores(captura)
        assert not vista.esta_completamente_vacio()
        await vista.analizar()

        resultado = vista.ultimo_resultado
        assert resultado["clasificacion"] == "SUBESPACIO"
        assert resultado["dimension"] == resultado["rango"] == len(indices_pivote)
        assert resultado["es_subespacio_cero"] is (not indices_pivote)
        assert resultado["base"] == tuple(vectores[indice] for indice in indices_pivote)
        assert resultado["etiquetas_generadores_base"] == tuple(
            f"v_{indice + 1}" for indice in indices_pivote
        )
        pasos = vista.reproductor_pasos.pasos
        assert pasos[0].descripcion == "Matriz de generadores V"
        assert paso_base in [paso.descripcion for paso in pasos]

    asyncio.run(construir_pagina(monkeypatch, "espacios_subespacios", _comprobar))


@pytest.mark.parametrize(("dimension", "ecuacion", "termino"), [
    (3, "x1+x2+x3=0", "0"),
    (2, "x1+x2=1", "1"),
])
def test_demostracion_restricciones(monkeypatch, dimension, ecuacion, termino):
    """Comprueba soluciones exactas y paridad al convertir a matriz aumentada."""
    async def _comprobar(vista, _cliente):
        captura = vista.captura
        captura.establecer_dimension_ambiente(dimension)
        captura.selector.set_value("ecuaciones")
        captura.ecuaciones.set_value(ecuacion)
        await vista.analizar()

        resultado = vista.ultimo_resultado
        if termino == "0":
            assert resultado["clasificacion"] == "SUBESPACIO"
            assert resultado["contiene_origen"] is True
            assert resultado["dimension"] == 2
            assert resultado["base"] == (("-1", "1", "0"), ("-1", "0", "1"))
        else:
            assert resultado["clasificacion"] == "AFIN_NO_SUBESPACIO"
            assert resultado["contiene_origen"] is False
            assert resultado["base"] is None
            assert resultado["dimension_afin"] == 1
            assert resultado["particular"] == ("1", "0")
            assert resultado["direcciones"] == (("-1", "1"),)
            assert resultado["testigo"]["descripcion"]

        captura.selector.set_value("matriz")
        assert captura.obtener()["matriz_a"] == [["1"] * dimension]
        assert captura.obtener()["vector_b"] == [termino]
        await vista.analizar()
        assert vista.ultimo_resultado == resultado

    asyncio.run(construir_pagina(monkeypatch, "espacios_subespacios", _comprobar, {"modo": "restricciones"}))
