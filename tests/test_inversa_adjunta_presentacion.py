"""Pruebas de presentación de pasos, menor vacío, fracciones y singularidad por adjunta."""
import asyncio

import pytest
from nicegui import ui

from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import METODO_ADJUNTA
from src.frontend.vistas.algebra.operaciones_inversas.piezas._pasos_adjunta import (
    adaptar_pasos_adjunta,
    renderizar_cuerpo_adjunta,
)
from tests.comun_construccion_vistas import construir_pagina


def _textos_tarjeta(vista) -> str:
    etiquetas = [el.text for el in vista.contenedor_resultados.descendants() if isinstance(el, ui.label)]
    htmls = [el.content for el in vista.contenedor_resultados.descendants() if isinstance(el, ui.html)]
    return "\n".join([*etiquetas, *htmls])


def _recorrer_todos_los_pasos(reproductor) -> list[str]:
    textos = []
    for indice in range(len(reproductor.pasos)):
        reproductor.ir_a(indice)
        etiquetas = [el.text for el in reproductor.contenedor_cuerpo.descendants() if isinstance(el, ui.label)]
        htmls = [el.content for el in reproductor.contenedor_cuerpo.descendants() if isinstance(el, ui.html)]
        textos.append("\n".join([*etiquetas, *htmls]))
    return textos


def test_presentacion_adjunta_uno_por_uno_y_menor_vacio(monkeypatch):
    """La matriz 1×1 explica el menor vacío en base 1 y recorre toda la traza."""
    async def comprobar(vista, _cliente):
        """Calcula [[2]] por Adjunta y verifica menor vacío, adjunta y resultado."""
        vista.panel_matriz_cuadrada.cargar_matriz([["2"]])
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))

        assert vista.ultimo_resultado["estado"] == "EXITO"
        assert vista.ultimo_resultado["determinante_texto"] == "2"
        contenido = _textos_tarjeta(vista)
        assert "Adjunta" in contenido
        assert "det(A) = 2 ≠ 0" in contenido
        assert "menor M₁,₁ es vacío" in contenido

        textos_pasos = _recorrer_todos_los_pasos(vista.reproductor_pasos)
        texto_unido = "\n".join(textos_pasos)
        assert "Posición F1, C1" in texto_unido
        assert "menor vacío" in texto_unido
        assert "C₁,₁ = 1" in texto_unido

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def test_presentacion_adjunta_fraccionaria_y_comprobaciones(monkeypatch):
    """Las matrices con fracciones presentan menores en base 1, adjunta y 3 comprobaciones."""
    async def comprobar(vista, _cliente):
        """Calcula [[1/2, 1/3], [2/3, 3/4]] por Adjunta y recorre todas sus fases."""
        vista.panel_matriz_cuadrada.cargar_matriz([["1/2", "1/3"], ["2/3", "3/4"]])
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))

        assert vista.ultimo_resultado["estado"] == "EXITO"
        assert vista.ultimo_resultado["determinante_texto"] == "11/72"
        contenido = _textos_tarjeta(vista)
        assert "A · adj(A) = det(A) · I" in contenido
        assert "A · A⁻¹ = I" in contenido
        assert "A⁻¹ · A = I" in contenido
        assert "Matriz de menores M" in contenido
        assert "Matriz de cofactores C" in contenido
        assert "Matriz adjunta adj(A) = Cᵀ" in contenido

        reproductor = vista.reproductor_pasos
        assert len(reproductor.grupos) >= 6
        textos_pasos = _recorrer_todos_los_pasos(reproductor)
        texto_unido = "\n".join(textos_pasos)
        assert "Posición F1, C1" in texto_unido
        assert "Posición F2, C2" in texto_unido
        assert "Elimina F1 y C2" in texto_unido
        assert "Transposición: adj(A) = Cᵀ" in texto_unido

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


@pytest.mark.parametrize("celdas", [[["0"]], [["1", "2"], ["2", "4"]]])
def test_presentacion_adjunta_singular_conserva_procedimiento_y_glosa(monkeypatch, celdas):
    """En singularidad se conserva el procedimiento, la adjunta y el diagnóstico sin inversa."""
    async def comprobar(vista, _cliente):
        """Calcula matriz singular por Adjunta y verifica diagnóstico, traza y contexto IA."""
        vista.panel_matriz_cuadrada.cargar_matriz(celdas, conservar_ceros=True)
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))

        assert vista.ultimo_resultado["estado"] == "SINGULAR"
        contenido = _textos_tarjeta(vista)
        assert "Matriz singular: no tiene inversa" in contenido
        assert "A⁻¹ no existe" in contenido
        assert "A · adj(A) = det(A) · I" in contenido

        assert vista.reproductor_pasos is not None
        textos_pasos = _recorrer_todos_los_pasos(vista.reproductor_pasos)
        assert any("det(A) = 0" in texto for texto in textos_pasos)

        contexto = vista.obtener_contexto_ia()
        senales = vista.obtener_senales_ia()
        assert contexto.resultado["estado"] == "SINGULAR"
        assert contexto.resultado["metodo"] == METODO_ADJUNTA
        assert contexto.resultado["tiene_adjunta"] is True
        assert senales.estado == "singular"
        assert METODO_ADJUNTA in senales.banderas

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def test_adaptador_pasos_adjunta_tolera_tipo_desconocido_y_escapa_latex(monkeypatch):
    """Un tipo de paso no previsto y contenido con '<' se adaptan y renderizan de forma segura."""
    monkeypatch.setattr(ui, "run_javascript", lambda *_a, **_kw: None)
    pasos, grupos = adaptar_pasos_adjunta({
        "dimension": 1,
        "inversa": None,
        "grupos": [{"titulo": "Fase", "resumen": "1 paso", "tipo": "desconocido", "indices_pasos": [0]}],
        "pasos": [{
            "indice": 0,
            "tipo": "desconocido",
            "descripcion": "Paso <script>",
            "explicacion": "Detalle",
            "indice_grupo": 0,
            "matriz": None,
            "detalle_latex": "x < 1",
        }],
    })
    assert grupos[0].tipo == "otro"
    assert pasos[0].tipo == "otro"
    assert pasos[0].meta_explicar["operacion"] == "Paso <script>"

    contenedor = ui.column()
    try:
        renderizar_cuerpo_adjunta(pasos[0], contenedor)
        htmls = [el.content for el in contenedor.descendants() if isinstance(el, ui.html)]
        assert len(htmls) == 1
        assert "x &lt; 1" in htmls[0]
        assert "<script>" not in htmls[0]
    finally:
        contenedor.delete()
