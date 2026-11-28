"""Contrato unificado por método y captura canónica para matriz inversa."""
from __future__ import annotations

import json
import logging
import time
from decimal import Decimal
from fractions import Fraction
from typing import Any, TypedDict

from src.backend.constantes import (
    DIMENSION_MAXIMA_COFACTORES,
    DIMENSION_MAXIMA_INVERSA,
    ERROR,
    EXITO,
    LONGITUD_MAXIMA_CADENA_NUMERO,
    MENSAJE_NUMERO_DEMASIADO_LARGO,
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
_LIMITE_COMPONENTE_RACIONAL = 10**LONGITUD_MAXIMA_CADENA_NUMERO


class CapturaInversa(TypedDict):
    """Captura canónica compartida por cálculo, vigencia, historial, Glosa y PDF."""

    dimension: Any
    celdas: Any
    metodo: Any


def _decimal_a_texto(valor: Decimal) -> str:
    signo, digitos, exponente = valor.as_tuple()
    if exponente >= 0:
        longitud = 1 if valor.is_zero() else len(digitos) + exponente
    else:
        longitud = max(len(digitos) + 1, 2 - exponente)
    if signo + longitud > LONGITUD_MAXIMA_CADENA_NUMERO:
        raise ValueError(MENSAJE_NUMERO_DEMASIADO_LARGO)
    return format(valor, "f")


def _normalizar_celda_texto(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, str):
        return valor
    if isinstance(valor, Decimal) and valor.is_finite():
        return _decimal_a_texto(valor)
    if isinstance(valor, (int, Fraction)) and (
        not -_LIMITE_COMPONENTE_RACIONAL < valor.numerator < _LIMITE_COMPONENTE_RACIONAL
        or valor.denominator >= _LIMITE_COMPONENTE_RACIONAL
    ):
        raise ValueError(MENSAJE_NUMERO_DEMASIADO_LARGO)
    return str(valor)


def _normalizar_celdas(celdas: Any) -> tuple[Any, list[int] | None]:
    if not isinstance(celdas, (list, tuple)) or len(celdas) > DIMENSION_MAXIMA_INVERSA:
        return celdas, None
    matriz = []
    for indice_fila, fila in enumerate(celdas):
        if not isinstance(fila, (list, tuple)) or len(fila) > DIMENSION_MAXIMA_INVERSA:
            matriz.append(fila)
            continue
        textos = []
        for indice_columna, celda in enumerate(fila):
            try:
                textos.append(_normalizar_celda_texto(celda))
            except (ValueError, OverflowError):
                return celdas, [indice_fila, indice_columna]
        matriz.append(textos)
    return matriz, None


def _normalizar_metodo_captura(metodo: Any) -> Any:
    if metodo is None:
        return METODO_GAUSS_JORDAN
    if isinstance(metodo, str):
        candidato = metodo.strip().lower()
        if candidato in METODOS_INVERSA:
            return candidato
    return metodo


def _preparar_captura_inversa(
    dimension: Any, celdas: Any, metodo: Any,
) -> tuple[CapturaInversa, list[int] | None]:
    datos, coordenada = _normalizar_celdas(celdas)
    captura: CapturaInversa = {"dimension": dimension, "celdas": datos, "metodo": _normalizar_metodo_captura(metodo)}
    return captura, coordenada


def construir_captura_inversa(dimension: Any, celdas: Any, metodo: Any = None) -> CapturaInversa:
    """Construye la captura con texto exacto o conserva las celdas originales si exceden el límite."""
    captura, _ = _preparar_captura_inversa(dimension, celdas, metodo)
    return captura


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
    nombre_metodo = "Desconocido" if codigo == CODIGO_METODO_DESCONOCIDO else NOMBRES_METODOS_INVERSA[metodo]
    respuesta.update({
        "metodo": metodo,
        "metodo_nombre": nombre_metodo,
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
    captura, coordenada = _preparar_captura_inversa(dimension, celdas, metodo)
    metodo_valido, mensaje_metodo = validar_metodo_inversa(metodo)
    if mensaje_metodo is not None or metodo_valido is None:
        base = construir_resultado_vacio(
            ERROR, mensaje_metodo or "Método de inversión no reconocido.", opciones={"dimension": _dimension_segura(dimension)}
        )
        return _enriquecer_respuesta(base, captura["metodo"], CODIGO_METODO_DESCONOCIDO, captura, _limites_metodo(None))

    if coordenada is not None:
        fila, columna = coordenada
        mensaje = f"Error en A[{fila + 1},{columna + 1}]: {MENSAJE_NUMERO_DEMASIADO_LARGO}"
        base = construir_resultado_vacio(
            ERROR, mensaje, opciones={"dimension": _dimension_segura(dimension), "celda_error": coordenada},
        )
        return _enriquecer_respuesta(base, metodo_valido, CODIGO_CAPTURA_INVALIDA, captura, _limites_metodo(metodo_valido))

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
