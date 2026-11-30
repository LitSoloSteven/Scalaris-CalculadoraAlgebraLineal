"""Adaptación de resultados y traza del motor de inversa por adjunta."""
from __future__ import annotations

from fractions import Fraction
from typing import Any

from src.backend.constantes import (
    DIMENSION_MAXIMA_COFACTORES,
    DIMENSION_MAXIMA_LATEX_INVERSA,
    EXITO,
    SINGULAR,
)
from src.backend.modelos.matriz import Matriz
from src.backend.resolutores.operaciones_matrices.compartido.formateadores import matriz_a_latex
from src.backend.resolutores.operaciones_matrices.inversa.contrato_adjunta import (
    ComprobacionAdjunta,
    DetalleCofactor,
    METODO_ADJUNTA,
    PasoAdjunta,
    ResultadoInversaAdjunta,
)
from src.backend.utilidades.formato.formateadores import formatear_fraccion_texto
from src.frontend.controladores.compartido.pasos.agrupacion_trazas import agrupar_traza

_FASES_ADJUNTA = {
    "planteamiento": ("planteamiento", "Planteamiento", "planteamiento"),
    "cofactor": ("menores_cofactores", "Menores y cofactores", "cofactor"),
    "determinante": ("determinante", "Determinante", "determinante"),
    "cofactores": ("matriz_cofactores", "Matriz de cofactores", "cofactores"),
    "transposicion": ("adjunta", "Transposición y adjunta", "transposicion"),
    "verificacion": ("verificacion", "Comprobaciones exactas", "verificacion"),
    "conclusion": ("conclusion", "Conclusión", "conclusion"),
}


def _identificar_fase_adjunta(paso: dict, tiene_inversa: bool) -> tuple[str, str, str]:
    tipo = paso["tipo"]
    if tipo == "division":
        titulo = "División por el determinante" if tiene_inversa else "Diagnóstico de singularidad"
        return "division", titulo, "division"
    return _FASES_ADJUNTA.get(tipo, (tipo, tipo.capitalize(), tipo))


def _formatear_valor_opcional(valor: Fraction | int | None) -> str | None:
    return formatear_fraccion_texto(valor) if valor is not None else None


def _matriz_a_latex_condicional(matriz: Matriz | None, incluir_latex: bool) -> str | None:
    return matriz_a_latex(matriz) if (incluir_latex and matriz is not None) else None


def adaptar_detalle_cofactores(
    detalles: tuple[DetalleCofactor, ...], incluir_latex: bool
) -> list[dict[str, Any]]:
    """Convierte los menores y cofactores exactos a coordenadas visibles desde uno."""
    adaptados: list[dict[str, Any]] = []
    for detalle in detalles:
        fila, columna = detalle["fila"], detalle["columna"]
        adaptados.append({
            "fila": fila,
            "columna": columna,
            "fila_visible": fila + 1,
            "columna_visible": columna + 1,
            "filas_originales": [indice + 1 for indice in detalle["filas_originales"]],
            "columnas_originales": [indice + 1 for indice in detalle["columnas_originales"]],
            "matriz_menor": detalle["matriz_menor"],
            "matriz_menor_latex": _matriz_a_latex_condicional(detalle["matriz_menor"], incluir_latex),
            "valor_menor": detalle["valor_menor"],
            "valor_menor_texto": formatear_fraccion_texto(detalle["valor_menor"]),
            "signo": detalle["signo"],
            "cofactor": detalle["cofactor"],
            "cofactor_texto": formatear_fraccion_texto(detalle["cofactor"]),
            "menor_vacio": bool(detalle["menor_vacio"]),
        })
    return adaptados


def _adaptar_paso_adjunta(
    paso: PasoAdjunta,
    indice_grupo: int,
    incluir_latex: bool,
    mapa_cofactores: dict[tuple[int, int], dict[str, Any]],
) -> dict[str, Any]:
    coordenada = paso["coordenada"]
    detalle_cofactor = (
        mapa_cofactores.get(coordenada)
        if paso["tipo"] == "cofactor" and coordenada is not None
        else None
    )
    return {
        "indice": paso["indice"],
        "tipo": paso["tipo"],
        "descripcion": paso["descripcion"],
        "explicacion": paso["explicacion"],
        "indice_grupo": indice_grupo,
        "matriz": paso["matriz"],
        "matriz_latex": _matriz_a_latex_condicional(paso["matriz"], incluir_latex),
        "coordenada": list(coordenada) if coordenada is not None else None,
        "coordenada_visible": [coordenada[0] + 1, coordenada[1] + 1] if coordenada is not None else None,
        "valor": paso["valor"],
        "valor_texto": _formatear_valor_opcional(paso["valor"]),
        "detalle_latex": paso["detalle"],
        "detalle_cofactor": detalle_cofactor,
    }


def adaptar_traza_adjunta(
    traza: tuple[PasoAdjunta, ...],
    detalles_adaptados: list[dict[str, Any]],
    dimension: int,
    tiene_inversa: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Agrupa la traza en fases didácticas y enriquece cada paso para la interfaz."""
    if not traza:
        return [], []
    incluir_latex = 1 <= dimension <= DIMENSION_MAXIMA_LATEX_INVERSA
    grupos, posiciones = agrupar_traza(
        list(traza),
        lambda paso, _indice: _identificar_fase_adjunta(paso, tiene_inversa),
    )
    for grupo in grupos:
        cantidad = len(grupo["indices_pasos"])
        grupo["resumen"] = "1 paso" if cantidad == 1 else f"{cantidad} pasos"

    mapa_cofactores = {(detalle["fila"], detalle["columna"]): detalle for detalle in detalles_adaptados}
    pasos = [
        _adaptar_paso_adjunta(paso, posiciones[posicion], incluir_latex, mapa_cofactores)
        for posicion, paso in enumerate(traza)
    ]
    return pasos, grupos


def adaptar_comprobaciones_adjunta(
    comprobaciones: tuple[ComprobacionAdjunta, ...], incluir_latex: bool
) -> list[dict[str, Any]]:
    """Convierte las comprobaciones exactas del motor al formato común de resultados."""
    return [
        {
            "clave": comprobacion["clave"],
            "titulo": comprobacion["descripcion"],
            "coincide": bool(comprobacion["coincide"]),
            "producto": comprobacion["producto"],
            "esperado": comprobacion["esperado"],
            "detalle_latex": comprobacion["detalle_latex"] if incluir_latex else None,
            "traza": [],
        }
        for comprobacion in comprobaciones
    ]


def _resolver_dimension_resultado(resultado_motor: ResultadoInversaAdjunta, captura: dict[str, Any]) -> int:
    dim_motor = resultado_motor["dimension"]
    if type(dim_motor) is int and dim_motor > 0:
        return dim_motor
    dim_captura = captura.get("dimension")
    if type(dim_captura) is int and dim_captura > 0:
        return dim_captura
    return 0


def _construir_datos_adjunta(
    resultado_motor: ResultadoInversaAdjunta,
    detalles_adaptados: list[dict[str, Any]],
    incluir_latex: bool,
) -> dict[str, Any]:
    return {
        "menores": resultado_motor["menores"],
        "menores_latex": _matriz_a_latex_condicional(resultado_motor["menores"], incluir_latex),
        "cofactores": resultado_motor["cofactores"],
        "cofactores_latex": _matriz_a_latex_condicional(resultado_motor["cofactores"], incluir_latex),
        "adjunta": resultado_motor["adjunta"],
        "adjunta_latex": _matriz_a_latex_condicional(resultado_motor["adjunta"], incluir_latex),
        "detalle_cofactores": detalles_adaptados,
        "nodos_cofactores": resultado_motor["nodos_cofactores"],
        "limite_nodos": resultado_motor["limite_nodos"],
    }


def _procesar_contenido_valido(
    resultado_motor: ResultadoInversaAdjunta, dimension: int, incluir_latex: bool
) -> dict[str, Any]:
    detalles = adaptar_detalle_cofactores(resultado_motor["detalle_cofactores"], incluir_latex)
    pasos, grupos = adaptar_traza_adjunta(
        resultado_motor["traza"], detalles, dimension, resultado_motor["inversa"] is not None
    )
    comprobaciones = adaptar_comprobaciones_adjunta(resultado_motor["comprobaciones"], incluir_latex)
    datos_adjunta = _construir_datos_adjunta(resultado_motor, detalles, incluir_latex)
    return {
        "inversa": resultado_motor["inversa"],
        "pasos": pasos,
        "grupos": grupos,
        "comprobaciones": comprobaciones,
        "datos_adjunta": datos_adjunta,
        "total_cofactores": len(detalles),
    }


def _contenido_error() -> dict[str, Any]:
    return {
        "inversa": None,
        "pasos": [],
        "grupos": [],
        "comprobaciones": [],
        "datos_adjunta": None,
        "total_cofactores": 0,
    }


def _estadisticas_adjunta(
    resultado_motor: ResultadoInversaAdjunta, contenido: dict[str, Any]
) -> dict[str, int]:
    return {
        "total": len(contenido["pasos"]),
        "fases": len(contenido["grupos"]),
        "cofactores": contenido["total_cofactores"],
        "comprobaciones": len(contenido["comprobaciones"]),
        "nodos_cofactores": resultado_motor["nodos_cofactores"],
        "limite_nodos": resultado_motor["limite_nodos"],
    }


def _limites_adjunta(resultado_motor: ResultadoInversaAdjunta) -> dict[str, int]:
    return {
        "dimension_maxima": DIMENSION_MAXIMA_COFACTORES,
        "limite_nodos": resultado_motor["limite_nodos"],
        "nodos_cofactores": resultado_motor["nodos_cofactores"],
    }


def adaptar_resultado_adjunta(
    resultado_motor: ResultadoInversaAdjunta,
    matriz_a: Matriz | None,
    captura: dict[str, Any],
    tiempo_s: float,
) -> dict[str, Any]:
    """Ensambla la respuesta completa del controlador a partir del motor de adjunta."""
    estado = resultado_motor["estado"]
    dimension = _resolver_dimension_resultado(resultado_motor, captura)
    matriz_resuelta = resultado_motor["matriz_a"] if resultado_motor["matriz_a"] is not None else matriz_a
    es_valido = estado in (EXITO, SINGULAR)
    incluir_latex = es_valido and 1 <= dimension <= DIMENSION_MAXIMA_LATEX_INVERSA
    contenido = _procesar_contenido_valido(resultado_motor, dimension, incluir_latex) if es_valido else _contenido_error()
    determinante, inversa = resultado_motor["determinante"], contenido["inversa"]
    return {
        "estado": estado,
        "mensaje": resultado_motor["mensaje"],
        "dimension": dimension,
        "tiempo_transcurrido_segundos": round(tiempo_s, 4),
        "determinante": determinante,
        "determinante_texto": _formatear_valor_opcional(determinante),
        "matriz_a": matriz_resuelta,
        "matriz_a_latex": _matriz_a_latex_condicional(matriz_resuelta, incluir_latex),
        "inversa": inversa,
        "inversa_latex": _matriz_a_latex_condicional(inversa, incluir_latex),
        "pasos": contenido["pasos"],
        "grupos": contenido["grupos"],
        "estadisticas": _estadisticas_adjunta(resultado_motor, contenido),
        "comprobaciones": contenido["comprobaciones"],
        "celda_error": None,
        "metodo": METODO_ADJUNTA,
        "metodo_nombre": "Adjunta",
        "codigo": resultado_motor["codigo"],
        "captura": captura,
        "limites": _limites_adjunta(resultado_motor),
        "datos_adjunta": contenido["datos_adjunta"],
    }
