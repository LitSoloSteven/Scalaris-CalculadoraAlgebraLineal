"""Pruebas del contrato por método, captura canónica y adaptador de adjunta."""
import json
from decimal import Decimal
from fractions import Fraction

import pytest

from src.ai.huellas import calcular_huella
from src.backend.resolutores.operaciones_matrices.determinante import cofactores
from src.backend.resolutores.operaciones_matrices.inversa import inversa_adjunta
from src.frontend.controladores.algebra.operaciones_inversas import (
    ControladorOperacionesInversas,
    METODO_ADJUNTA,
    METODO_GAUSS_JORDAN,
    construir_captura_inversa,
    procesar_captura_inversa,
)
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    CODIGO_CAPTURA_INVALIDA,
    CODIGO_DIMENSION_EXCEDIDA,
    CODIGO_ENTRADA_INVALIDA,
    CODIGO_INVERSA_CALCULADA,
    CODIGO_MATRIZ_SINGULAR,
    CODIGO_METODO_DESCONOCIDO,
    CODIGO_PRESUPUESTO_EXCEDIDO,
    CODIGO_VERIFICACION_INCONSISTENTE,
)

CLAVES_HEREDADAS_INVERSA = {
    "estado",
    "mensaje",
    "dimension",
    "tiempo_transcurrido_segundos",
    "determinante",
    "determinante_texto",
    "matriz_a",
    "matriz_a_latex",
    "inversa",
    "inversa_latex",
    "pasos",
    "grupos",
    "estadisticas",
    "comprobaciones",
    "celda_error",
}


def test_entrada_heredada_conserva_esquema_y_resultado():
    """ControladorOperacionesInversas.procesar_inversa mantiene exactamente sus 15 claves."""
    carga = json.dumps({"dimension": 2, "datos": [["1", "2"], ["3", "4"]]})
    resultado = ControladorOperacionesInversas.procesar_inversa(carga)
    assert set(resultado) == CLAVES_HEREDADAS_INVERSA
    assert resultado["estado"] == "EXITO"
    assert resultado["determinante"] == Fraction(-2)
    assert resultado["inversa"].datos == [
        [Fraction(-2), Fraction(1)],
        [Fraction(3, 2), Fraction(-1, 2)],
    ]


def test_captura_canonica_preserva_decimales_independencia_y_huella():
    """La captura normalizada conserva decimales largos, no muta la fuente y distingue método."""
    origen = [["0.12345678901234567890123456789", Decimal("2.5")], ["0", 1]]
    captura_gj = construir_captura_inversa(2, origen)
    captura_adj = construir_captura_inversa(2, origen, METODO_ADJUNTA)
    origen[0][0] = "999"

    assert captura_gj["dimension"] == 2
    assert captura_gj["metodo"] == METODO_GAUSS_JORDAN
    assert captura_adj["metodo"] == METODO_ADJUNTA
    assert captura_gj["celdas"][0] == ["0.12345678901234567890123456789", "2.5"]
    assert captura_gj["celdas"][1] == ["0", "1"]
    assert calcular_huella(captura_gj) != calcular_huella(captura_adj)


def test_omision_de_metodo_selecciona_gauss_jordan_y_conserva_exactitud():
    """Omitir método o pasar None despacha a Gauss-Jordan preservando fracciones y decimales."""
    celdas = [["0.12345678901234567890123456789", "0"], ["0", "1/3"]]
    por_omision = procesar_captura_inversa(2, celdas)
    con_none = procesar_captura_inversa(2, celdas, None)
    explicito = procesar_captura_inversa(2, celdas, METODO_GAUSS_JORDAN)
    heredado = ControladorOperacionesInversas.procesar_inversa(
        json.dumps({"dimension": 2, "datos": celdas})
    )

    for respuesta in (por_omision, con_none, explicito):
        assert respuesta["estado"] == "EXITO"
        assert respuesta["codigo"] == CODIGO_INVERSA_CALCULADA
        assert respuesta["metodo"] == METODO_GAUSS_JORDAN
        assert respuesta["datos_adjunta"] is None
        assert respuesta["determinante"] == heredado["determinante"]
        assert respuesta["inversa"].datos == heredado["inversa"].datos


def test_adjunta_uno_por_uno_explica_menor_vacio():
    """Para [[2]], la adjunta es [[1]], la inversa [[1/2]] y el menor vacío usa base 1."""
    res = procesar_captura_inversa(1, [["2"]], METODO_ADJUNTA)
    assert res["estado"] == "EXITO"
    assert res["codigo"] == CODIGO_INVERSA_CALCULADA
    assert res["determinante"] == Fraction(2)
    assert res["datos_adjunta"]["adjunta"].datos == [[Fraction(1)]]
    assert res["inversa"].datos == [[Fraction(1, 2)]]
    detalle = res["datos_adjunta"]["detalle_cofactores"][0]
    assert detalle["menor_vacio"] is True
    assert detalle["fila_visible"] == 1
    assert detalle["columna_visible"] == 1


def test_adjunta_fraccionaria_y_cruzada_coinciden_con_gauss_jordan():
    """Valida fracciones exactas, decimales largos y paridad con Gauss-Jordan."""
    frac = procesar_captura_inversa(2, [["1/2", "1/3"], ["2/3", "3/4"]], METODO_ADJUNTA)
    assert frac["estado"] == "EXITO"
    assert frac["determinante"] == Fraction(11, 72)
    assert frac["inversa"].datos == [
        [Fraction(54, 11), Fraction(-24, 11)],
        [Fraction(-48, 11), Fraction(36, 11)],
    ]
    assert [c["clave"] for c in frac["comprobaciones"]] == ["a_adjunta", "derecha", "izquierda"]
    assert all(c["coincide"] is True for c in frac["comprobaciones"])

    cruz_gj = procesar_captura_inversa(2, [["1", "2"], ["3", "4"]], METODO_GAUSS_JORDAN)
    cruz_adj = procesar_captura_inversa(2, [["1", "2"], ["3", "4"]], METODO_ADJUNTA)
    assert cruz_adj["determinante"] == cruz_gj["determinante"] == Fraction(-2)
    assert cruz_adj["inversa"].datos == cruz_gj["inversa"].datos == [
        [Fraction(-2), Fraction(1)],
        [Fraction(3, 2), Fraction(-1, 2)],
    ]

    decimal_largo = "0.12345678901234567890123456789"
    res_dec = procesar_captura_inversa(1, [[decimal_largo]], METODO_ADJUNTA)
    assert res_dec["determinante"] == Fraction(decimal_largo)
    assert res_dec["inversa"].datos == [[1 / Fraction(decimal_largo)]]


def test_traza_adjunta_adaptada_mantiene_fases_y_coordenadas_visibles():
    """Los pasos agrupados corresponden a sus fases y los cofactores enlazan coordenadas base 1."""
    res = procesar_captura_inversa(2, [["1", "2"], ["3", "4"]], METODO_ADJUNTA)
    pasos, grupos = res["pasos"], res["grupos"]
    tipos_esperados = {
        "planteamiento",
        "cofactor",
        "determinante",
        "cofactores",
        "transposicion",
        "division",
        "verificacion",
        "conclusion",
    }
    assert tipos_esperados.issubset({paso["tipo"] for paso in pasos})
    for paso in pasos:
        ig = paso["indice_grupo"]
        assert 0 <= ig < len(grupos)
        assert paso["indice"] in grupos[ig]["indices_pasos"]
        if paso["tipo"] == "cofactor":
            assert paso["coordenada_visible"] == [paso["coordenada"][0] + 1, paso["coordenada"][1] + 1]
            assert paso["detalle_cofactor"] is not None


@pytest.mark.parametrize("celdas,adjunta_esperada", [
    ([["0"]], [[Fraction(1)]]),
    ([["1", "2"], ["2", "4"]], [[Fraction(4), Fraction(-2)], [Fraction(-2), Fraction(1)]]),
])
def test_adjunta_singular_conserva_procedimiento_y_diagnostico(celdas, adjunta_esperada):
    """Una matriz singular conserva adjunta, traza, diagnóstico y comprobación A·adj(A)=0."""
    res = procesar_captura_inversa(len(celdas), celdas, METODO_ADJUNTA)
    assert res["estado"] == "SINGULAR"
    assert res["codigo"] == CODIGO_MATRIZ_SINGULAR
    assert res["determinante"] == Fraction(0)
    assert res["inversa"] is None
    assert res["datos_adjunta"]["adjunta"].datos == adjunta_esperada
    assert len(res["pasos"]) > 0
    assert any(grupo["titulo"] == "Diagnóstico de singularidad" for grupo in res["grupos"])
    assert [c["clave"] for c in res["comprobaciones"]] == ["a_adjunta"]
    assert res["comprobaciones"][0]["coincide"] is True


@pytest.mark.parametrize("metodo", ["lu", "", 123, True])
def test_metodo_desconocido_devuelve_error_y_preserva_captura(metodo):
    """Un método no reconocido se rechaza con código propio sin mutar la captura."""
    celdas = [["1", "0"], ["0", "1"]]
    res = procesar_captura_inversa(2, celdas, metodo)
    assert res["estado"] == "ERROR"
    assert res["codigo"] == CODIGO_METODO_DESCONOCIDO
    assert res["captura"] == {"dimension": 2, "celdas": celdas, "metodo": metodo}


@pytest.mark.parametrize("dimension,celdas,celda_error", [
    (2, [["1", "2"], ["abc", "4"]], [1, 0]),
    (2, [["1/0", "2"], ["3", "4"]], [0, 0]),
    (1, [["1e5"]], [0, 0]),
    (0, [[]], None),
    (51, [["0"] * 51] * 51, None),
    (True, [["1"]], None),
    (2, [["1", "2"], ["3"]], None),
])
def test_captura_invalida_reporta_codigo_y_coordenada(dimension, celdas, celda_error):
    """Los fallos de captura devuelven CAPTURA_INVALIDA y conservan la entrada recibida."""
    res = procesar_captura_inversa(dimension, celdas, METODO_ADJUNTA)
    assert res["estado"] == "ERROR"
    assert res["codigo"] == CODIGO_CAPTURA_INVALIDA
    assert res["celda_error"] == celda_error
    assert res["captura"]["dimension"] == dimension
    assert res["captura"]["metodo"] == METODO_ADJUNTA


def test_dimension_excedida_en_adjunta_mantiene_gauss_jordan_disponible():
    """Dimensión 9 falla en Adjunta con DIMENSION_ADJUNTA_EXCEDIDA pero funciona en Gauss-Jordan."""
    identidad_9 = [["1" if f == c else "0" for c in range(9)] for f in range(9)]
    res_adj = procesar_captura_inversa(9, identidad_9, METODO_ADJUNTA)
    assert res_adj["estado"] == "ERROR"
    assert res_adj["codigo"] == CODIGO_DIMENSION_EXCEDIDA
    assert res_adj["limites"]["dimension_maxima"] == 8
    assert res_adj["captura"]["celdas"] == identidad_9

    res_gj = procesar_captura_inversa(9, identidad_9, METODO_GAUSS_JORDAN)
    assert res_gj["estado"] == "EXITO"
    assert res_gj["codigo"] == CODIGO_INVERSA_CALCULADA


def test_presupuesto_agotado_y_fallo_de_verificacion_se_distinguen(monkeypatch):
    """Presupuesto agotado, fallo de verificación y racional excesivo informan su código exacto."""
    monkeypatch.setattr(cofactores, "MAXIMO_NODOS_COFACTORES", 3)
    res_presupuesto = procesar_captura_inversa(2, [["1", "2"], ["3", "4"]], METODO_ADJUNTA)
    assert res_presupuesto["estado"] == "ERROR"
    assert res_presupuesto["codigo"] == CODIGO_PRESUPUESTO_EXCEDIDO
    assert res_presupuesto["limites"]["nodos_cofactores"] > res_presupuesto["limites"]["limite_nodos"]
    assert res_presupuesto["captura"]["celdas"] == [["1", "2"], ["3", "4"]]

    monkeypatch.undo()
    monkeypatch.setattr(
        inversa_adjunta,
        "_comprobar_identidad",
        lambda *_args: {
            "clave": "derecha",
            "descripcion": "A · A⁻¹ = I",
            "coincide": False,
            "producto": None,
            "esperado": None,
            "detalle_latex": None,
        },
    )
    res_verif = procesar_captura_inversa(2, [["1", "2"], ["3", "4"]], METODO_ADJUNTA)
    assert res_verif["estado"] == "ERROR"
    assert res_verif["codigo"] == CODIGO_VERIFICACION_INCONSISTENTE
    assert res_verif["inversa"] is None
    assert res_verif["captura"]["metodo"] == METODO_ADJUNTA


def test_racional_excesivo_rechazado_por_motor_omite_latex():
    """Una entrada que excede el presupuesto de bits conserva captura y no serializa LaTeX."""
    celda = "9" * 200
    celdas = [[celda for _ in range(3)] for _ in range(3)]
    res = procesar_captura_inversa(3, celdas, METODO_ADJUNTA)
    assert res["estado"] == "ERROR"
    assert res["codigo"] == CODIGO_ENTRADA_INVALIDA
    assert res["matriz_a_latex"] is None
    assert res["captura"] == {"dimension": 3, "celdas": celdas, "metodo": METODO_ADJUNTA}
