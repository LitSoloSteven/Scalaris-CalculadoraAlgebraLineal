"""Pruebas de exportación PDF, vigencia, accesibilidad y casos reproducibles en inversa."""
import asyncio
from fractions import Fraction
from pathlib import Path
import re

import pytest
from nicegui import ui

from src.ai.huellas import calcular_huella
from src.frontend.componentes.exportacion_pdf.montaje import boton as modulo_boton
from src.frontend.componentes.exportacion_pdf.montaje.secuencia import preparar_secuencia
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    METODO_ADJUNTA,
    METODO_GAUSS_JORDAN,
)
from src.frontend.controladores.exportacion_pdf.documento.documento import generar_pdf
from src.frontend.controladores.exportacion_pdf.documento.figuras import preparar_figuras
from tests.comun_construccion_vistas import construir_pagina
from tests.comun_exportacion_algebra import regiones_control
from tests.comun_exportacion_pdf import PORTADA, crear_captura


def _textos_etiquetas(contenedor) -> list[str]:
    """Recopila los textos visibles de etiquetas dentro de un contenedor NiceGUI."""
    return [el.text for el in contenedor.descendants() if isinstance(el, ui.label)]


def _capturar_secuencia_y_regiones(vista, control) -> tuple[list[str], list[str], list[str]]:
    """Extrae las claves de secuencia temporal y de regiones montadas sin mutar el reproductor."""
    reproductor = vista.reproductor_pasos
    indice_inicial = reproductor.indice_actual if reproductor else None
    with preparar_secuencia("inversa", control.enlace) as temporal:
        regiones_seq = [el for el in temporal.descendants() if "data-pdf-captura" in el._props]
        claves_seq = [el._props["data-pdf-captura"] for el in regiones_seq]
        etiquetas_entrada = _textos_etiquetas(regiones_seq[0])
    if reproductor is not None:
        assert reproductor.indice_actual == indice_inicial
    assert temporal.is_deleted
    claves_visibles = [el._props["data-pdf-captura"] for el in regiones_control(control)]
    return claves_seq, etiquetas_entrada, claves_visibles


def test_enlace_pdf_conserva_captura_canonica_y_entrada_documental(monkeypatch):
    """EnlacePDF usa captura canónica para huella y etiquetas legibles en la secuencia PDF."""
    async def comprobar(vista, cliente):
        """Calcula por Adjunta y verifica entrada canónica, documental y limpieza temporal."""
        vista.panel_matriz_cuadrada.cargar_matriz([["1", "2"], ["3", "4"]])
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))
        control = vista.actualizar_exportacion_pdf.__self__

        entrada = control.enlace.entrada()
        assert entrada == {"dimension": 2, "celdas": [["1", "2"], ["3", "4"]], "metodo": METODO_ADJUNTA}
        assert calcular_huella(entrada) != calcular_huella({**entrada, "metodo": METODO_GAUSS_JORDAN})

        documental = control.enlace.entrada_documental()
        assert documental == {"metodo": "Adjunta", "dimension": "2×2", "matriz_a": [["1", "2"], ["3", "4"]]}
        assert control.enlace.entrada() == entrada

        elementos_previos = set(cliente.elements)
        claves_seq, etiquetas_entrada, _ = _capturar_secuencia_y_regiones(vista, control)
        assert claves_seq[0] == "inversa-entrada"
        assert "inversa-paso-1" in claves_seq
        assert sum("-paso-" in clave for clave in claves_seq) <= 3
        assert "Método" in etiquetas_entrada and "Adjunta" in etiquetas_entrada
        assert "Matriz A" in etiquetas_entrada
        assert "celdas" not in etiquetas_entrada and METODO_ADJUNTA not in etiquetas_entrada
        assert set(cliente.elements) == elementos_previos

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def _preparar_capturas_y_figuras(vista, control, resultado: dict) -> tuple[list[dict], list[dict]]:
    """Arma las capturas válidas de secuencia y regiones para el resultado actual."""
    claves_seq, _, claves_visibles = _capturar_secuencia_y_regiones(vista, control)
    claves = [*claves_seq, *(c for c in claves_visibles if c != "inversa-procedimiento")]
    capturas = [crear_captura(clave) for clave in claves]
    return capturas, preparar_figuras("inversa", resultado, capturas)


def _matriz_identidad(dimension: int) -> list[list[str]]:
    """Construye una matriz identidad en texto de la dimensión indicada."""
    filas = []
    for fila in range(dimension):
        filas.append(["1" if fila == col else "0" for col in range(dimension)])
    return filas


def _hay_boton_pdf_visible(cliente) -> bool:
    """Indica si el árbol del cliente contiene un botón Exportar PDF visible."""
    for elemento in cliente.elements.values():
        if isinstance(elemento, ui.button) and elemento.text == "Exportar PDF" and elemento.visible:
            return True
    return False


@pytest.mark.parametrize(
    "metodo,nombre_metodo",
    [(METODO_GAUSS_JORDAN, "Gauss-Jordan"), (METODO_ADJUNTA, "Adjunta")],
)
def test_comprobacion_cruzada_en_pdf_y_consumo_compartido(monkeypatch, metodo, nombre_metodo):
    """[[1,2],[3,4]] coincide en PDF, historial, Glosa y copia para ambos métodos."""
    async def comprobar(vista, _cliente):
        """Valida consistencia cruzada entre resultado, contexto IA, historial y PDF."""
        vista.panel_matriz_cuadrada.cargar_matriz([["1", "2"], ["3", "4"]])
        vista.seleccionar_metodo(metodo)
        await vista.calcular(ui.button("Calcular"))
        resultado = vista.ultimo_resultado
        assert resultado["determinante"] == Fraction(-2)
        assert resultado["inversa"].datos == [[Fraction(-2), Fraction(1)], [Fraction(3, 2), Fraction(-1, 2)]]

        assert vista.obtener_contexto_ia().resultado["metodo"] == metodo
        assert vista.historial[0]["metodo"] == metodo
        control = vista.actualizar_exportacion_pdf.__self__
        assert control.enlace.vigente(resultado)

        capturas, figuras = _preparar_capturas_y_figuras(vista, control, resultado)
        assert all(f"Método: {nombre_metodo}." in fig["descripcion"] for fig in figuras)
        documento, _ = generar_pdf("inversa", dict(PORTADA), resultado, capturas)
        assert documento.startswith(b"%PDF-") and nombre_metodo.encode("ascii") in documento
        titulos = [b"Datos Introducidos", b"Paso Intermedio 1", b"Estado de la Matriz Inversa", b"Resultado de la Inversi", b"Comprobaciones de la Inversa"]
        posiciones = [documento.index(titulo) for titulo in titulos]
        assert posiciones == sorted(posiciones)

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


@pytest.mark.parametrize(
    "celdas,estado_esperado,det_esperado",
    [
        ([["2"]], "EXITO", Fraction(2)),
        ([["1/2", "1/3"], ["2/3", "3/4"]], "EXITO", Fraction(11, 72)),
        ([["1", "2"], ["2", "4"]], "SINGULAR", Fraction(0)),
    ],
)
def test_casos_didacticos_adjunta_en_pdf(monkeypatch, celdas, estado_esperado, det_esperado):
    """Los casos didácticos de Adjunta generan PDF con método y comprobaciones vigentes."""
    async def comprobar(vista, _cliente):
        """Genera PDF para 1×1, fracciones y singularidad conservando método."""
        vista.panel_matriz_cuadrada.cargar_matriz(celdas)
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))
        resultado = vista.ultimo_resultado
        assert resultado["estado"] == estado_esperado
        assert resultado["determinante"] == det_esperado
        control = vista.actualizar_exportacion_pdf.__self__

        capturas, figuras = _preparar_capturas_y_figuras(vista, control, resultado)
        assert all("Método: Adjunta." in fig["descripcion"] for fig in figuras)
        if estado_esperado == "SINGULAR":
            assert any("matriz singular" in fig["descripcion"] for fig in figuras)
            assert any(fig["imagen"].clave == "inversa-comprobaciones" for fig in figuras)

        documento, _ = generar_pdf("inversa", dict(PORTADA), resultado, capturas)
        assert documento.startswith(b"%PDF-") and b"Adjunta" in documento

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def test_error_adjunta_no_ofrece_ni_genera_pdf(monkeypatch):
    """Una dimensión fuera de límite en Adjunta no monta botón PDF ni permite generar."""
    async def comprobar(vista, cliente):
        """Calcula matriz 9×9 en Adjunta y verifica ausencia de exportación."""
        vista.panel_matriz_cuadrada.cargar_matriz(_matriz_identidad(9))
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))
        assert vista.ultimo_resultado["estado"] == "ERROR"
        assert not _hay_boton_pdf_visible(cliente)
        with pytest.raises(ValueError):
            preparar_figuras("inversa", vista.ultimo_resultado, [crear_captura("inversa-resumen")])

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def _aplicar_cambio_exportacion(vista, control, cambio: str) -> None:
    """Aplica una mutación controlada durante la exportación asíncrona."""
    if cambio == "editar":
        vista.panel_matriz_cuadrada.celdas[0][0].set_value("9")
    elif cambio == "cambiar_metodo":
        vista.seleccionar_metodo(METODO_GAUSS_JORDAN)
    elif cambio == "aba_metodo":
        vista.seleccionar_metodo(METODO_GAUSS_JORDAN)
        vista.seleccionar_metodo(METODO_ADJUNTA)
    elif cambio == "revision":
        vista._revision_captura += 1
    elif cambio == "limpiar":
        vista.limpiar_todo()
    elif cambio == "cerrar":
        control.dialogo.dialogo.close()


@pytest.mark.parametrize(
    "cambio",
    ["ninguno", "editar", "cambiar_metodo", "aba_metodo", "revision", "limpiar", "cerrar"],
)
def test_invalidacion_de_exportacion_pendiente_en_adjunta(monkeypatch, cambio):
    """Cualquier edición, cambio de método, revisión, limpieza o cierre bloquea la descarga."""
    async def comprobar(vista, _cliente):
        """Ejecuta generación PDF con mutación concurrente y valida bloqueo de descarga."""
        vista.panel_matriz_cuadrada.cargar_matriz([["1", "2"], ["3", "4"]])
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))
        control = vista.actualizar_exportacion_pdf.__self__
        control.abrir()
        for clave, valor in PORTADA.items():
            control.dialogo.campos[clave].set_value(valor)

        capturas = [crear_captura(clave) for clave in ("inversa-resumen", "inversa-resultado", "inversa-comprobaciones")]
        descargas = []
        monkeypatch.setattr(ui, "download", lambda *args, **kwargs: descargas.append((args, kwargs)))

        async def capturar(_identificador):
            """Devuelve capturas sintéticas tras verificar raíz DOM."""
            return capturas

        async def trabajar(funcion, *argumentos):
            """Aplica la carrera solicitada antes de completar ReportLab."""
            _aplicar_cambio_exportacion(vista, control, cambio)
            return funcion(*argumentos)

        monkeypatch.setattr(modulo_boton, "capturar_regiones", capturar)
        monkeypatch.setattr(modulo_boton.run, "io_bound", trabajar)
        await control.generar()

        assert len(descargas) == int(cambio == "ninguno")
        assert not control.ocupado
        if cambio == "revision":
            assert not control.enlace.vigente(control.resultado)

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


@pytest.mark.parametrize("metodo", [METODO_GAUSS_JORDAN, METODO_ADJUNTA])
@pytest.mark.parametrize("celdas", [[["1", "2"], ["3", "4"]], [["1", "2"], ["2", "4"]]])
def test_formulas_accesibles_y_resistencia_cifras_largas(monkeypatch, metodo, celdas):
    """Las fórmulas son enfocables con teclado y las cifras largas conservan exactitud sin truncarse."""
    async def comprobar(vista, _cliente):
        """Verifica atributos ARIA en fórmulas y clase inversa-dato sin elipsis."""
        vista.panel_matriz_cuadrada.cargar_matriz(celdas)
        vista.seleccionar_metodo(metodo)
        await vista.calcular(ui.button("Calcular"))
        htmls_latex = [
            el.content for el in vista.contenedor_resultados.descendants()
            if isinstance(el, ui.html) and "matematicas-desplazamiento" in el.content
        ]
        assert htmls_latex
        assert all('tabindex="0"' in html and 'role="region"' in html and 'aria-label="' in html for html in htmls_latex)

        etiquetas_datos = [
            el for el in vista.contenedor_resultados.descendants()
            if isinstance(el, ui.label) and "inversa-dato" in el._classes
        ]
        assert etiquetas_datos

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def test_resistencia_fraccion_larga_y_reglas_css_con_tokens(monkeypatch):
    """Una fracción extensa no se trunca con elipsis y el CSS usa solo tokens de foco."""
    async def comprobar(vista, _cliente):
        """Calcula fracción larga por Adjunta y verifica su presentación completa."""
        fraccion_larga = "1000000000000000003/2000000000000000005"
        vista.panel_matriz_cuadrada.cargar_matriz([[fraccion_larga]])
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))
        assert vista.ultimo_resultado["determinante_texto"] == fraccion_larga
        etiquetas = [
            el for el in vista.contenedor_resultados.descendants()
            if isinstance(el, ui.label) and fraccion_larga in el.text
        ]
        assert etiquetas
        assert all("..." not in el.text and "inversa-dato" in el._classes for el in etiquetas)

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))

    css = Path("src/frontend/recursos/css/algebra/matrices/vistas_inversa.css").read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\s*\(", css)
    assert "var(--focus-ring)" in css
    assert "font-variant-numeric: tabular-nums" in css
