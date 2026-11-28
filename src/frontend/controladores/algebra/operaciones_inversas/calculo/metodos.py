"""Contrato unificado por método y captura canónica para matriz inversa."""
from __future__ import annotations

import json
import logging
import time
from decimal import Decimal
from typing import Any, TypedDict

from src.backend.constantes import (
    DIMENSION_MAXIMA_COFACTORES,
    DIMENSION_MAXIMA_INVERSA,
    ERROR,
    EXITO,
    SINGULAR,
)
from src.backend.modelos.matriz import Matriz
from src.backend.resolutores.operaciones_matrices.determinante.cofactores import (
    ErrorPresupuestoCofactores,
    MAXIMO_NODOS_COFACTORES,
)
from src.backend.resolutores.operaciones_matrices.inversa.captura_inversa import (
    construir_resultado_vacio,
    validar_y_parsear_matriz_cuadrada,
)
from src.backend.resolutores.operaciones_matrices.inversa.contrato_adjunta import (
    CODIGO_DIMENSION_EXCEDIDA,
    CODIGO_ENTRADA_INVALIDA,
    CODIGO_INVERSA_CALCULADA,
    CODIGO_MATRIZ_SINGULAR,
    CODIGO_PRESUPUESTO_EXCEDIDO,
    CODIGO_VERIFICACION_INCONSISTENTE,
    METODO_ADJUNTA,
)
from src.backend.resolutores.operaciones_matrices.inversa.inversa_adjunta import calcular_inversa_adjunta
from src.frontend.controladores.algebra.operaciones_inversas.calculo.adaptador_adjunta import adaptar_resultado_adjunta
from src.frontend.controladores.algebra.operaciones_inversas.calculo.controlador_operaciones_inversas import (
    ControladorOperacionesInversas,
)

registro = logging.getLogger(__name__)

METODO_GAUSS_JORDAN = "gauss_jordan"
METODOS_INVERSA = (METODO_GAUSS_JORDAN, METODO_ADJUNTA)
NOMBRES_METODOS_INVERSA = {METODO_GAUSS_JORDAN: "Gauss-Jordan", METODO_ADJUNTA: "Adjunta"}

CODIGO_METODO_DESCONOCIDO = "METODO_DESCONOCIDO"
CODIGO_CAPTURA_INVALIDA = "CAPTURA_INVALIDA"
CODIGO_ERROR_INTERNO = "ERROR_INTERNO"


class CapturaInversa(TypedDict):
    """Captura canónica compartida por cálculo, vigencia, historial, Glosa y PDF."""

    dimension: Any
    celdas: Any
    metodo: Any


def _normalizar_celda_texto(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, str):
        return valor
    if isinstance(valor, Decimal) and valor.is_finite():
        return format(valor, "f")
    return str(valor)


def _normalizar_celdas(celdas: Any) -> Any:
    if not isinstance(celdas, (list, tuple)):
        return celdas
    return [
        [_normalizar_celda_texto(celda) for celda in fila] if isinstance(fila, (list, tuple)) else fila
        for fila in celdas
    ]


def _normalizar_metodo_captura(metodo: Any) -> Any:
    if metodo is None:
        return METODO_GAUSS_JORDAN
    if isinstance(metodo, str):
        candidato = metodo.strip().lower()
        if candidato in METODOS_INVERSA:
            return candidato
    return metodo


def construir_captura_inversa(dimension: Any, celdas: Any, metodo: Any = None) -> CapturaInversa:
    """Construye una captura canónica independiente preservando decimales como texto."""
    return {"dimension": dimension, "celdas": _normalizar_celdas(celdas), "metodo": _normalizar_metodo_captura(metodo)}


def validar_metodo_inversa(metodo: Any = None) -> tuple[str | None, str | None]:
    """Valida el método solicitado y selecciona Gauss-Jordan cuando se omite."""
    if metodo is None:
        return METODO_GAUSS_JORDAN, None
    if isinstance(metodo, str):
        candidato = metodo.strip().lower()
        if candidato in METODOS_INVERSA:
            return candidato, None
    return None, "Método de inversión no reconocido. Elige Gauss-Jordan o Adjunta."


def _limites_metodo(metodo: str | None, nodos: int = 0) -> dict[str, Any]:
    if metodo == METODO_ADJUNTA:
        return {
            "dimension_maxima": DIMENSION_MAXIMA_COFACTORES,
            "limite_nodos": MAXIMO_NODOS_COFACTORES,
            "nodos_cofactores": nodos,
        }
    return {"dimension_maxima": DIMENSION_MAXIMA_INVERSA, "limite_nodos": None, "nodos_cofactores": 0}


def _enriquecer_respuesta(
    base: dict[str, Any], metodo: Any, codigo: str, captura: CapturaInversa, limites: dict[str, Any]
) -> dict[str, Any]:
    respuesta = dict(base)
    respuesta.update({
        "metodo": metodo,
        "metodo_nombre": NOMBRES_METODOS_INVERSA.get(metodo, "Desconocido"),
        "codigo": codigo,
        "captura": captura,
        "limites": limites,
        "datos_adjunta": None,
    })
    return respuesta


def _dimension_segura(dimension: Any) -> int:
    return dimension if isinstance(dimension, int) and not isinstance(dimension, bool) and dimension > 0 else 0


def _codigo_gauss_jordan(estado: str) -> str:
    if estado == EXITO:
        return CODIGO_INVERSA_CALCULADA
    if estado == SINGULAR:
        return CODIGO_MATRIZ_SINGULAR
    return CODIGO_ERROR_INTERNO


def _procesar_gauss_jordan(dimension: int, captura: CapturaInversa) -> dict[str, Any]:
    carga = json.dumps({"dimension": dimension, "datos": captura["celdas"]})
    resultado = ControladorOperacionesInversas.procesar_inversa(carga)
    return _enriquecer_respuesta(
        resultado,
        METODO_GAUSS_JORDAN,
        _codigo_gauss_jordan(resultado.get("estado", ERROR)),
        captura,
        _limites_metodo(METODO_GAUSS_JORDAN),
    )


def _respuesta_error_presupuesto(
    matriz_a: Matriz, error: ErrorPresupuestoCofactores, captura: CapturaInversa, tiempo_s: float
) -> dict[str, Any]:
    base = construir_resultado_vacio(
        ERROR, str(error), opciones={"dimension": matriz_a.filas, "tiempo_s": tiempo_s, "matriz_a": matriz_a}
    )
    limites = {"dimension_maxima": DIMENSION_MAXIMA_COFACTORES, "limite_nodos": error.limite, "nodos_cofactores": error.nodos}
    return _enriquecer_respuesta(base, METODO_ADJUNTA, CODIGO_PRESUPUESTO_EXCEDIDO, captura, limites)


def _respuesta_error_interno_adjunta(matriz_a: Matriz, captura: CapturaInversa, tiempo_s: float) -> dict[str, Any]:
    mensaje = "Ocurrió un error inesperado al calcular la inversa por adjunta. Inténtalo de nuevo."
    base = construir_resultado_vacio(
        ERROR, mensaje, opciones={"dimension": matriz_a.filas, "tiempo_s": tiempo_s, "matriz_a": matriz_a}
    )
    return _enriquecer_respuesta(base, METODO_ADJUNTA, CODIGO_ERROR_INTERNO, captura, _limites_metodo(METODO_ADJUNTA))


def _procesar_adjunta(matriz_a: Matriz, captura: CapturaInversa) -> dict[str, Any]:
    inicio = time.perf_counter()
    try:
        resultado_motor = calcular_inversa_adjunta(matriz_a)
    except ErrorPresupuestoCofactores as error:
        return _respuesta_error_presupuesto(matriz_a, error, captura, time.perf_counter() - inicio)
    except Exception:
        registro.exception("Error inesperado en calcular_inversa_adjunta")
        return _respuesta_error_interno_adjunta(matriz_a, captura, time.perf_counter() - inicio)
    return adaptar_resultado_adjunta(resultado_motor, matriz_a, captura, time.perf_counter() - inicio)


def procesar_captura_inversa(dimension: Any, celdas: Any, metodo: Any = None) -> dict[str, Any]:
    """Valida captura y método, despacha al motor elegido y conserva la entrada."""
    captura = construir_captura_inversa(dimension, celdas, metodo)
    metodo_valido, mensaje_metodo = validar_metodo_inversa(metodo)
    if mensaje_metodo is not None or metodo_valido is None:
        base = construir_resultado_vacio(
            ERROR, mensaje_metodo or "Método de inversión no reconocido.", opciones={"dimension": _dimension_segura(dimension)}
        )
        return _enriquecer_respuesta(base, captura["metodo"], CODIGO_METODO_DESCONOCIDO, captura, _limites_metodo(None))

    matriz_a, dimension_valida, error_captura = validar_y_parsear_matriz_cuadrada(
        {"dimension": dimension, "datos": captura["celdas"]}
    )
    if error_captura is not None or matriz_a is None:
        base = error_captura or construir_resultado_vacio(ERROR, "Datos inválidos.")
        return _enriquecer_respuesta(base, metodo_valido, CODIGO_CAPTURA_INVALIDA, captura, _limites_metodo(metodo_valido))

    if metodo_valido == METODO_ADJUNTA:
        return _procesar_adjunta(matriz_a, captura)
    return _procesar_gauss_jordan(dimension_valida, captura)


__all__ = [
    "CODIGO_CAPTURA_INVALIDA",
    "CODIGO_DIMENSION_EXCEDIDA",
    "CODIGO_ENTRADA_INVALIDA",
    "CODIGO_ERROR_INTERNO",
    "CODIGO_INVERSA_CALCULADA",
    "CODIGO_MATRIZ_SINGULAR",
    "CODIGO_METODO_DESCONOCIDO",
    "CODIGO_PRESUPUESTO_EXCEDIDO",
    "CODIGO_VERIFICACION_INCONSISTENTE",
    "CapturaInversa",
    "METODO_ADJUNTA",
    "METODO_GAUSS_JORDAN",
    "METODOS_INVERSA",
    "NOMBRES_METODOS_INVERSA",
    "construir_captura_inversa",
    "procesar_captura_inversa",
    "validar_metodo_inversa",
]
