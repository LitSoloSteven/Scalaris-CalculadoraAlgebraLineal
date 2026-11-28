"""Contratos de estilo iterativo, previa matemática unificada y contraste en Medianoche."""
import asyncio
from pathlib import Path
import re

from nicegui import ui
import pytest

from src.backend.resolutores.sistemas_lineales.iterativos.limites_iterativos import (
    MAXIMO_ITERACIONES_ITERATIVO,
)
from src.frontend.componentes.raices.captura.previa_expresion_raices import (
    MENSAJE_PREVIA_ERROR,
    MENSAJE_PREVIA_VACIA,
)
from src.frontend.controladores.algebra.sistemas_lineales.resolucion.controlador_iterativos import (
    MAXIMO_INICIAL,
    TOLERANCIA_INICIAL,
)
from src.frontend.controladores.raices.metodos_cerrados.adaptadores import BISECCION
from tests import test_cumplimiento_reglas as reglas
from tests.comun import RAIZ
from tests.comun_construccion_vistas import VISTAS_RUTAS, construir_pagina
from tests.comun_estilos import analizar_tokens, bloque_css, hexadecimal_a_rgb, razon_contraste
from tests.test_metodos_cerrados_calculo import montar_vista


def _etiquetas(contenedor) -> list[str]:
    return [elemento.text for elemento in contenedor.descendants() if isinstance(elemento, ui.label)]


def _htmls(contenedor) -> list[str]:
    return [elemento.content for elemento in contenedor.descendants() if isinstance(elemento, ui.html)]


def _normalizar_id_math(bloque_html: str) -> str:
    return re.sub(r'id="reproductor-matematicas-\d+"', 'id="reproductor-matematicas-N"', bloque_html)


def test_parametros_iterativos_usan_estilo_proyecto_y_conservan_contrato(monkeypatch):
    """Tolerancia y máximo usan matriz-entrada, conservan límites y cambian de modo sin perder valores."""
    monkeypatch.setitem(
        VISTAS_RUTAS,
        "metodos_iterativos",
        ("algebra.sistemas_lineales.vista_metodos_iterativos", "VistaMetodosIterativos"),
    )

    async def comprobar(vista, _cliente):
        """Comprueba clases, atributos, cambio de modo y marcas de error en ambos parámetros."""
        captura = vista.captura
        for campo in (captura.tolerancia, captura.maximo):
            assert {"matriz-entrada", "w-full", "min-w-0"}.issubset(campo._classes)
            assert "outlined" not in campo._props

        assert captura.tolerancia.value == TOLERANCIA_INICIAL
        assert captura.tolerancia._props.get("data-solo-numerico") == "true"
        assert captura.maximo.value == MAXIMO_INICIAL
        assert captura.maximo._props.get("inputmode") == "numeric"
        assert captura.maximo._props.get("hint") == f"De 1 a {MAXIMO_ITERACIONES_ITERATIVO}"

        captura.tolerancia.set_value("0.005")
        captura.maximo.set_value("25")
        captura.cambiar_modo("ecuaciones")
        assert captura.tolerancia.visible and captura.maximo.visible
        assert captura.tolerancia.value == "0.005" and captura.maximo.value == "25"
        captura.cambiar_modo("matriz")
        assert captura.tolerancia.value == "0.005" and captura.maximo.value == "25"

        captura.marcar_diagnostico({"campo": "maximo_iteraciones", "fila": None, "columna": None})
        assert captura.maximo._props.get("error") is True
        assert captura.maximo._props.get("aria-invalid") == "true"
        captura.tolerancia.set_value("0.01")
        assert "error" not in captura.maximo._props

    asyncio.run(construir_pagina(monkeypatch, "metodos_iterativos", comprobar))


def test_css_entradas_define_foco_directo_y_error_visible():
    """Las entradas con matriz-entrada directa exponen anillo de foco y borde de error."""
    css = Path("src/frontend/recursos/css/componentes/componentes_entradas.css").read_text(encoding="utf-8")
    foco = bloque_css(css, ".matriz-entrada.q-field--focused .q-field__control,")
    error = bloque_css(css, ".matriz-entrada.q-field--error .q-field__control {")
    assert "outline: 2px solid var(--focus-ring)" in foco
    assert "var(--error)" in error


async def _capturar_previa_abiertos(vista, _cliente, html_abiertos: list[str]) -> None:
    assert vista.previa_formula.estado.text == MENSAJE_PREVIA_VACIA
    vista.expresion.set_value("5*x**2")
    await vista.previa_formula._tarea
    html_abiertos.extend(_htmls(vista.previa_formula.region))
    assert len(html_abiertos) == 1
    assert vista.previa_formula.estado.text == ""


async def _comprobar_flujo_previa_cerrados(monkeypatch, html_abiertos: list[str]) -> None:
    async with montar_vista(monkeypatch, BISECCION) as (vista, _cliente):
        captura = vista.captura
        assert "Ctrl+Mayús+Espacio para abrir Símbolos" in (captura.expresion.slots["hint"].template or "")
        assert captura.previa_expresion.estado.text == MENSAJE_PREVIA_VACIA
        assert not list(captura.previa_expresion.region.descendants())

        captura.expresion.set_value("x^2")
        captura.expresion.set_value("5*x**2")
        await captura.previa_expresion._tarea
        html_cerrados = _htmls(captura.previa_expresion.region)
        assert len(html_cerrados) == 1
        assert _normalizar_id_math(html_cerrados[0]) == _normalizar_id_math(html_abiertos[0])
        assert not _etiquetas(captura.previa_expresion.region)
        assert "matematicas-desplazamiento" in html_cerrados[0]

        captura.expresion.set_value("<img src=x onerror=alert(1)>")
        assert not list(captura.previa_expresion.region.descendants())
        await captura.previa_expresion._tarea
        assert captura.previa_expresion.estado.text == MENSAJE_PREVIA_ERROR
        assert "<img" not in captura.previa_expresion.estado.text

        captura.expresion.set_value("sin(x) + " + " + ".join(["x"] * 12))
        assert captura.unidad.visible
        await captura.previa_expresion._tarea
        assert len(_htmls(captura.previa_expresion.region)) == 1
        assert captura.previa_expresion.estado.text == ""

        vista.limpiar_todo()
        assert captura.previa_expresion.estado.text == MENSAJE_PREVIA_VACIA
        assert not list(captura.previa_expresion.region.descendants())


def test_previa_matematica_unificada_entre_cerrados_y_abiertos(monkeypatch):
    """Compara la salida de 5*x**2 en ambas vistas reales y valida estados de cerrados."""
    html_abiertos = []

    async def comprobar_abiertos(vista, cliente):
        """Captura la vista previa de métodos abiertos para contrastarla con cerrados."""
        await _capturar_previa_abiertos(vista, cliente, html_abiertos)

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", comprobar_abiertos))
    asyncio.run(_comprobar_flujo_previa_cerrados(monkeypatch, html_abiertos))


async def _verificar_secciones_cerrados(monkeypatch) -> None:
    async with montar_vista(monkeypatch, BISECCION) as (vista, cliente):
        secundarias = next(
            el for el in cliente.elements.values() if "metodos-cerrados-secundarias" in el._classes
        )
        descendientes = list(secundarias.descendants())
        for seccion in (vista.captura.seccion_avanzado, vista.captura.seccion_sintaxis, vista.acciones.seccion):
            assert seccion in descendientes
            assert seccion._props.get("header-class") == "metodos-raices-plegable-cabecera"
        assert vista.acciones.seccion._props.get("caption") == "Sin cálculos guardados"

        vista.cargar_captura({
            "expresion": "x^2 - 2", "extremo_izquierdo": "1", "extremo_derecho": "2",
            "unidad_angular": "radianes", "limite_iteraciones": "50",
        })
        await vista.resolver()
        assert vista.acciones.seccion._props.get("caption") == "1 cálculo guardado"


def test_subtitulos_plegables_cerrados_tienen_contraste_aa_en_medianoche(monkeypatch):
    """Los subtítulos de cerrados usan --text-sec solo en Medianoche y superan 4.5:1 sobre --bg-elevated."""
    css = Path("src/frontend/recursos/css/numericos/raices/estructura_metodos_raices.css").read_text(encoding="utf-8")
    regla = bloque_css(
        css,
        'html[data-tema="medianoche"] .metodos-cerrados-secundarias .metodos-raices-plegable-cabecera .q-item__label--caption {',
    )
    assert "color: var(--text-sec);" in regla

    medianoche = analizar_tokens("src/frontend/recursos/css/base/tokens.css")["medianoche"]
    razon = razon_contraste(
        hexadecimal_a_rgb(medianoche["--text-sec"]),
        hexadecimal_a_rgb(medianoche["--bg-elevated"]),
    )
    assert razon >= 4.5
    asyncio.run(_verificar_secciones_cerrados(monkeypatch))


@pytest.mark.parametrize("comprobar", [
    reglas.test_limites_tamanio_y_complejidad,
    reglas.test_docstrings_publicos,
    reglas.test_identificadores_idioma_y_ascii,
    reglas.test_comentarios_y_textos_limpios,
    reglas.test_reglas_css,
    reglas.test_reglas_python_frontend,
])
def test_archivos_modificados_y_nuevos_cumplen_reglas(monkeypatch, comprobar):
    """Audita límites, estilo, idioma y limpieza en los archivos modificados y nuevos."""
    rutas = (
        RAIZ / "src/frontend/recursos/css/componentes/componentes_entradas.css",
        RAIZ / "src/frontend/vistas/algebra/sistemas_lineales/captura/captura_iterativa.py",
        RAIZ / "src/frontend/componentes/raices/captura/previa_expresion_raices.py",
        RAIZ / "src/frontend/vistas/raices/metodos_abiertos/vista_metodos_abiertos.py",
        RAIZ / "src/frontend/vistas/raices/metodos_cerrados/captura/captura.py",
        RAIZ / "src/frontend/recursos/css/numericos/raices/estructura_metodos_raices.css",
        RAIZ / "tests/test_iterativos_raices_captura_contraste.py",
    )
    monkeypatch.setattr(reglas, "RUTAS_AUDITADAS", rutas)
    comprobar()
