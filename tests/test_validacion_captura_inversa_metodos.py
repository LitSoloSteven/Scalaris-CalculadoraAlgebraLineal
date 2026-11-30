"""Regresiones de validación en la captura de ambos métodos de inversa."""

from decimal import Decimal
from fractions import Fraction

import pytest

from src.backend.constantes import LONGITUD_MAXIMA_CADENA_NUMERO, MENSAJE_NUMERO_DEMASIADO_LARGO
from src.frontend.controladores.algebra.operaciones_inversas import (
    METODO_ADJUNTA,
    METODO_GAUSS_JORDAN,
    construir_captura_inversa,
    procesar_captura_inversa,
)
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    CODIGO_CAPTURA_INVALIDA,
    CODIGO_METODO_DESCONOCIDO,
)


@pytest.mark.parametrize("metodo", [[], ["adjunta"], {}, {"metodo": "adjunta"}])
def test_metodo_no_textual_devuelve_error_estructurado(metodo):
    """Un contenedor inválido conserva la captura y recibe un diagnóstico de método."""
    celdas = [["2"]]
    resultado = procesar_captura_inversa(1, celdas, metodo)

    assert resultado["estado"] == "ERROR"
    assert resultado["codigo"] == CODIGO_METODO_DESCONOCIDO
    assert resultado["metodo"] == metodo
    assert resultado["metodo_nombre"] == "Desconocido"
    assert resultado["captura"] == {"dimension": 1, "celdas": celdas, "metodo": metodo}


@pytest.mark.parametrize("metodo", [METODO_GAUSS_JORDAN, METODO_ADJUNTA])
@pytest.mark.parametrize("valor", [
    pytest.param(10**5000, id="entero"),
    pytest.param(Fraction(1, 10**5000), id="fraccion"),
    pytest.param(Decimal("1E+500"), id="decimal-grande"),
    pytest.param(Decimal("1E-500"), id="decimal-pequeno"),
])
def test_numero_nativo_excesivo_devuelve_error_de_celda(metodo, valor):
    """Ambos métodos identifican la celda rechazada y conservan la entrada original."""
    celdas = [["1", "0"], [valor, "1"]]
    resultado = procesar_captura_inversa(2, celdas, metodo)

    assert resultado["estado"] == "ERROR"
    assert resultado["codigo"] == CODIGO_CAPTURA_INVALIDA
    assert resultado["celda_error"] == [1, 0]
    assert resultado["mensaje"] == f"Error en A[2,1]: {MENSAJE_NUMERO_DEMASIADO_LARGO}"
    assert resultado["captura"] == {"dimension": 2, "celdas": celdas, "metodo": metodo}
    assert resultado["inversa"] is None


def test_decimal_nativo_en_limite_conserva_texto_exacto():
    """Admite el último decimal fijo válido y conserva los ceros significativos."""
    coeficiente = "0." + "0" * (LONGITUD_MAXIMA_CADENA_NUMERO - 3) + "1"
    captura = construir_captura_inversa(2, [[Decimal(coeficiente), Decimal("2.500")], [1, Fraction(1, 3)]])

    assert captura["celdas"] == [[coeficiente, "2.500"], ["1", "1/3"]]
