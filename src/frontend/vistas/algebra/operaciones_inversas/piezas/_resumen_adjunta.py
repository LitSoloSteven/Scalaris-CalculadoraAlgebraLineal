"""Resumen de matrices intermedias, singularidad y límites de inversa por adjunta."""
from __future__ import annotations

from typing import Any

from nicegui import ui

from src.backend.constantes import DIMENSION_MAXIMA_COFACTORES, DIMENSION_MAXIMA_INVERSA
from src.backend.resolutores.operaciones_matrices.determinante.cofactores import MAXIMO_NODOS_COFACTORES
from src.frontend.componentes.reproductor_pasos.formato.cuerpos import renderizar_latex
from src.frontend.componentes.reproductor_pasos.formato.html_tablas import html_tabla_matriz
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    CODIGO_DIMENSION_EXCEDIDA,
    CODIGO_PRESUPUESTO_EXCEDIDO,
    METODO_GAUSS_JORDAN,
)
from src.frontend.controladores.algebra.operaciones_inversas.contexto.presentacion import preparar_opciones_inversa


def _renderizar_bloque_matriz(
    titulo: str,
    matriz: Any,
    latex: str | None,
    etiqueta_latex: str,
    mostrar_latex: bool,
) -> None:
    ui.label(titulo).classes("text-sm font-semibold texto-principal")
    if mostrar_latex and latex:
        renderizar_latex(f"{etiqueta_latex} = {latex}", componer=False)
    elif matriz is not None:
        ui.html(html_tabla_matriz(matriz))


_MATRICES_RESUMEN_ADJUNTA = (
    ("Matriz de menores M", "menores", "menores_latex", "M"),
    ("Matriz de cofactores C", "cofactores", "cofactores_latex", "C"),
    ("Matriz adjunta adj(A) = Cᵀ", "adjunta", "adjunta_latex", r"\operatorname{adj}(A)"),
)


def _renderizar_nota_adjunta(resultado: dict) -> None:
    if resultado.get("inversa") is not None:
        det_texto = resultado.get("determinante_texto") or ""
        ui.label(
            f"Inversa exacta: A⁻¹ = (1 / det(A)) · adj(A), con det(A) = {det_texto}."
        ).classes("texto-secundario fuente-pequena inversa-dato")
        return
    ui.label(
        "Como det(A) = 0, no se divide entre el determinante y A⁻¹ no existe."
    ).classes("texto-secundario fuente-pequena inversa-dato")


def renderizar_resumen_matrices_adjunta(resultado: dict, dimension: int) -> None:
    """Presenta menores, cofactores, adjunta y fórmula final con desplazamiento seguro."""
    datos_adjunta = resultado.get("datos_adjunta")
    if not isinstance(datos_adjunta, dict):
        return
    mostrar_latex = preparar_opciones_inversa(dimension)["mostrar_latex"]
    with (
        ui.expansion("Menores, cofactores y matriz adjunta", icon="grid_view", value=dimension <= 4)
        .classes("w-full mt-4 panel-tarjeta")
        .props('header-class="font-bold texto-principal text-sm"'),
        ui.column().classes("w-full min-w-0 gap-4 p-3"),
    ):
        if dimension == 1:
            ui.label(
                "En matrices 1×1 el menor M₁,₁ es vacío y su determinante vale 1 por convención."
            ).classes("texto-secundario text-sm")
        for titulo, clave_matriz, clave_latex, etiqueta_latex in _MATRICES_RESUMEN_ADJUNTA:
            _renderizar_bloque_matriz(
                titulo,
                datos_adjunta.get(clave_matriz),
                datos_adjunta.get(clave_latex),
                etiqueta_latex,
                mostrar_latex,
            )
        _renderizar_nota_adjunta(resultado)


def renderizar_singular_adjunta(resultado: dict, dimension: int) -> None:
    """Presenta el diagnóstico de singularidad por adjunta conservando matrices intermedias."""
    mostrar_latex = preparar_opciones_inversa(dimension)["mostrar_latex"]
    with ui.column().classes("panel-tarjeta p-6 w-full min-w-0 mb-6 gap-3").props("data-pdf-captura=inversa-resultado"):
        ui.label("Matriz singular (det(A) = 0)").classes("text-lg font-bold texto-principal")
        ui.label(
            "Como det(A) = 0, no es posible dividir entre el determinante y A⁻¹ no existe (inversa ausente). "
            "Se conservan menores, cofactores y adjunta calculados de forma exacta."
        ).classes("text-sm texto-secundario")
        ui.label("Matriz evaluada A:").classes("text-sm font-semibold texto-principal mt-2")
        if mostrar_latex and resultado.get("matriz_a_latex"):
            renderizar_latex(f"A = {resultado['matriz_a_latex']}", componer=False)
        elif resultado.get("matriz_a"):
            ui.html(html_tabla_matriz(resultado["matriz_a"]))
        renderizar_resumen_matrices_adjunta(resultado, dimension)


def renderizar_recuperacion_limite_adjunta(vista: Any, resultado: dict) -> None:
    """Explica límites de dimensión o presupuesto y permite cambiar a Gauss-Jordan."""
    codigo = resultado.get("codigo")
    if codigo not in (CODIGO_DIMENSION_EXCEDIDA, CODIGO_PRESUPUESTO_EXCEDIDO):
        return
    limites = resultado.get("limites") or {}
    dim_max = limites.get("dimension_maxima", DIMENSION_MAXIMA_COFACTORES)
    limite_nodos = limites.get("limite_nodos", MAXIMO_NODOS_COFACTORES)
    nodos = limites.get("nodos_cofactores", 0)
    with ui.column().classes("panel-tarjeta p-5 w-full mt-2 gap-3"):
        if codigo == CODIGO_DIMENSION_EXCEDIDA:
            ui.label("Dimensión fuera del alcance de Adjunta").classes("text-base font-bold texto-principal")
            ui.label(
                f"El método por adjunta admite hasta {dim_max}×{dim_max}. Tu matriz se conserva intacta y "
                f"puedes cambiar a Gauss-Jordan (admite hasta {DIMENSION_MAXIMA_INVERSA}×{DIMENSION_MAXIMA_INVERSA})."
            ).classes("text-sm texto-secundario")
        else:
            ui.label("Presupuesto de cofactores agotado").classes("text-base font-bold texto-principal")
            ui.label(
                f"El cálculo superó el presupuesto de {limite_nodos} nodos de cofactores (alcanzó {nodos}). "
                "Tu matriz se conserva intacta y puedes cambiar a Gauss-Jordan."
            ).classes("text-sm texto-secundario")
        if callable(getattr(vista, "seleccionar_metodo", None)):
            ui.button(
                "Cambiar a Gauss-Jordan",
                on_click=lambda: vista.seleccionar_metodo(METODO_GAUSS_JORDAN),
                color=None,
            ).classes("boton-principal w-fit min-h-[44px] px-4").props("ripple=false")
