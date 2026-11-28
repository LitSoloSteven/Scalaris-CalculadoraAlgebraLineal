"""Adaptación y renderizado de la traza didáctica por matriz adjunta."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from nicegui import ui

from src.frontend.componentes.reproductor_pasos.formato.cuerpos import renderizar_latex
from src.frontend.componentes.reproductor_pasos.formato.html_tablas import (
    html_tabla_aumentada,
    html_tabla_matriz,
)
from src.frontend.componentes.reproductor_pasos.formato.textos import limpiar_latex_plano
from src.frontend.componentes.reproductor_pasos.nucleo.modelo import GrupoReproductor, PasoReproductor

LINEAS_AYUDA_ADJUNTA = (
    "• Cada menor M_{i,j} se forma al quitar la fila i y la columna j conservando los índices originales desde 1.",
    "• El cofactor lleva signo alternado: C_{i,j} = (-1)^(i+j) · det(M_{i,j}).",
    "• En matrices 1×1 no existe una submatriz 0×0: por convención el menor vacío vale 1 y C_{1,1} = 1.",
    "• La adjunta es la transpuesta de cofactores: adj(A) = Cᵀ. Si det(A) ≠ 0, A⁻¹ = (1 / det(A)) · adj(A); si det(A) = 0, A⁻¹ no existe.",
)

TIPOS_LEYENDA_ADJUNTA = (
    "planteamiento",
    "menor",
    "expansion",
    "construccion",
    "operacion",
    "division",
    "verificacion",
    "final",
)

_MAPA_TIPOS_CATALOGO = {
    "planteamiento": ("planteamiento", "Planteamiento"),
    "cofactor": ("menor", "Cofactor"),
    "determinante": ("expansion", "Determinante"),
    "cofactores": ("construccion", "Cofactores"),
    "transposicion": ("operacion", "Adjunta"),
    "verificacion": ("verificacion", "Verificación"),
    "conclusion": ("final", "Conclusión"),
}


@dataclass(frozen=True)
class _CuerpoPasoAdjunta:
    """Contexto inmutable para renderizar un paso de la traza por adjunta."""

    paso: Mapping[str, Any]
    dimension: int
    tiene_inversa: bool


def _resolver_tipo_visual(tipo_origen: str, tiene_inversa: bool) -> tuple[str, str]:
    if tipo_origen == "division":
        return "division", "División" if tiene_inversa else "Diagnóstico"
    return _MAPA_TIPOS_CATALOGO.get(tipo_origen, ("otro", "Operación"))


def _construir_detalle_meta(paso: Mapping[str, Any]) -> dict[str, Any]:
    detalle: dict[str, Any] = {}
    if paso.get("coordenada_visible") is not None:
        detalle["coordenada_visible"] = paso["coordenada_visible"]
    if paso.get("valor_texto") is not None:
        detalle["valor"] = paso["valor_texto"]
    if paso.get("detalle_latex"):
        detalle["detalle_latex"] = paso["detalle_latex"]
    detalle_cofactor = paso.get("detalle_cofactor")
    if isinstance(detalle_cofactor, Mapping) and "menor_vacio" in detalle_cofactor:
        detalle["menor_vacio"] = bool(detalle_cofactor["menor_vacio"])
    return detalle


def _adaptar_grupo_adjunta(grupo: Mapping[str, Any], tiene_inversa: bool) -> GrupoReproductor:
    tipo_visual, _ = _resolver_tipo_visual(str(grupo.get("tipo", "otro")), tiene_inversa)
    return GrupoReproductor(
        titulo=str(grupo.get("titulo", "")),
        resumen=str(grupo.get("resumen", "")),
        tipo=tipo_visual,
        indices_pasos=tuple(grupo.get("indices_pasos", ())),
    )


def _adaptar_paso_adjunta(
    paso: Mapping[str, Any],
    indice: int,
    dimension: int,
    tiene_inversa: bool,
) -> PasoReproductor:
    tipo_origen = str(paso.get("tipo", "otro"))
    tipo_visual, etiqueta = _resolver_tipo_visual(tipo_origen, tiene_inversa)
    descripcion = str(paso.get("descripcion", ""))
    meta: dict[str, Any] = {
        "metodo": "adjunta",
        "tipo": tipo_origen,
        "operacion": limpiar_latex_plano(descripcion),
    }
    detalle_meta = _construir_detalle_meta(paso)
    if detalle_meta:
        meta["detalle"] = detalle_meta
    return PasoReproductor(
        indice=indice,
        tipo=tipo_visual,
        descripcion=descripcion,
        explicacion=str(paso.get("explicacion", "")),
        indice_grupo=int(paso.get("indice_grupo", 0)),
        cuerpo=_CuerpoPasoAdjunta(paso, dimension, tiene_inversa),
        etiqueta_tipo=etiqueta,
        meta_explicar=meta,
    )


def adaptar_pasos_adjunta(resultado: dict[str, Any]) -> tuple[tuple[PasoReproductor, ...], tuple[GrupoReproductor, ...]]:
    """Convierte pasos y grupos de adjunta al modelo compartido del reproductor."""
    tiene_inversa = resultado.get("inversa") is not None
    dimension = int(resultado.get("dimension", 0) or 0)
    grupos = tuple(_adaptar_grupo_adjunta(grupo, tiene_inversa) for grupo in resultado.get("grupos", ()))
    pasos = tuple(
        _adaptar_paso_adjunta(paso, indice, dimension, tiene_inversa)
        for indice, paso in enumerate(resultado.get("pasos", ()))
    )
    return pasos, grupos


def _renderizar_cofactor(paso_fuente: Mapping[str, Any], detalle: Mapping[str, Any]) -> None:
    fila = detalle["fila_visible"]
    columna = detalle["columna_visible"]
    signo = "+1" if detalle["signo"] > 0 else "-1"
    ui.label(
        f"Posición F{fila}, C{columna} · Signo (-1)^({fila}+{columna}) = {signo} "
        f"· det(M) = {detalle['valor_menor_texto']} · C = {detalle['cofactor_texto']}"
    ).classes("texto-principal font-medium text-sm")
    if detalle.get("menor_vacio"):
        ui.label(
            "Matriz 1×1: al eliminar F1 y C1 queda el menor vacío; por convención su "
            "determinante vale 1, por lo que C₁,₁ = 1."
        ).classes("texto-secundario text-sm")
    else:
        filas = ", ".join(f"F{indice}" for indice in detalle["filas_originales"])
        columnas = ", ".join(f"C{indice}" for indice in detalle["columnas_originales"])
        ui.label(
            f"Elimina F{fila} y C{columna}. Filas originales: {filas} · Columnas originales: {columnas}."
        ).classes("texto-secundario text-sm")
        matriz_menor = detalle.get("matriz_menor")
        if matriz_menor is not None:
            etiquetas = [f"C{indice}" for indice in detalle["columnas_originales"]]
            ui.html(html_tabla_aumentada(matriz_menor, matriz_menor.columnas, {"etiquetas_izquierda": etiquetas}))
    if paso_fuente.get("detalle_latex"):
        renderizar_latex(paso_fuente["detalle_latex"])


_ENCABEZADOS_FIJOS = {
    "planteamiento": "Fórmula general de la inversa por adjunta",
    "cofactores": "Matriz de cofactores C",
    "transposicion": "Transposición: adj(A) = Cᵀ",
    "verificacion": "Comprobación exacta con fracciones",
}


def _encabezado_paso_general(paso_fuente: Mapping[str, Any], tiene_inversa: bool) -> str | None:
    tipo = paso_fuente.get("tipo")
    if tipo in _ENCABEZADOS_FIJOS:
        return _ENCABEZADOS_FIJOS[tipo]
    if tipo == "determinante":
        valor_texto = paso_fuente.get("valor_texto")
        return f"Determinante exacto: det(A) = {valor_texto}" if valor_texto is not None else "Cálculo del determinante"
    if tipo == "division":
        return "División entre det(A)" if tiene_inversa else "Matriz singular: det(A) = 0, A⁻¹ no existe"
    if tipo == "conclusion":
        return "Resultado final certificado" if tiene_inversa else "Conclusión: matriz singular sin inversa"
    return None


def renderizar_cuerpo_adjunta(paso: PasoReproductor, contenedor: Any) -> None:
    """Renderiza un paso de la traza por adjunta con coordenadas desde uno y fórmulas seguras."""
    datos: _CuerpoPasoAdjunta = paso.cuerpo
    paso_fuente = datos.paso
    detalle_cofactor = paso_fuente.get("detalle_cofactor")
    with contenedor:
        if paso_fuente.get("tipo") == "cofactor" and isinstance(detalle_cofactor, Mapping):
            _renderizar_cofactor(paso_fuente, detalle_cofactor)
            return
        encabezado = _encabezado_paso_general(paso_fuente, datos.tiene_inversa)
        if encabezado:
            ui.label(encabezado).classes("texto-secundario fuente-pequena mb-2")
        if paso_fuente.get("matriz") is not None:
            ui.html(html_tabla_matriz(paso_fuente["matriz"]))
        if paso_fuente.get("detalle_latex"):
            renderizar_latex(paso_fuente["detalle_latex"])
