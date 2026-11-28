"""Pruebas de controles de encuadre, selección en curva y revocación en métodos abiertos."""
import asyncio
import math
from types import SimpleNamespace

from nicegui import ui
from nicegui.elements.plotly import Plotly
import pytest

from tests import test_cumplimiento_reglas as reglas
from tests.comun import RAIZ
from tests.comun_construccion_vistas import construir_pagina

_RUTAS_FASE = (
    RAIZ / "src/frontend/componentes/raices/captura/borrador_intervalo_raices.py",
    RAIZ / "src/frontend/vistas/raices/metodos_abiertos/grafica/encuadre.py",
    RAIZ / "src/frontend/vistas/raices/metodos_abiertos/grafica/figura.py",
    RAIZ / "src/frontend/vistas/raices/metodos_abiertos/grafica/seleccion_grafico.py",
    RAIZ / "src/frontend/vistas/raices/metodos_abiertos/grafica/vista_previa.py",
    RAIZ / "src/frontend/vistas/raices/metodos_abiertos/piezas_captura.py",
    RAIZ / "src/frontend/vistas/raices/metodos_abiertos/vista_metodos_abiertos.py",
    RAIZ / "tests/test_metodos_abiertos_controles_grafica.py",
)


def _evento_muestra(panel, indice: int):
    muestra = panel.respuesta["muestra"]
    return {"points": [{"curveNumber": 0, "pointIndex": indice, "customdata": panel.identidad,
                        "x": muestra["x"][indice], "y": muestra["y"][indice]}]}


def _relayout(previa, **datos):
    previa._encuadrar(SimpleNamespace(args={"identidad": previa.identidad, **datos}))


def test_controles_grafica_presentes_y_mismo_nodo_plotly(monkeypatch):
    """Expone los tres controles esperados y conserva el mismo nodo Plotly durante el flujo."""
    async def _comprobar(vista, cliente):
        botones = {b._props.get("label") or b.text: b for b in cliente.elements.values() if isinstance(b, ui.button)}
        for texto in ("Ajustar al intervalo", "Restablecer vista", "Seleccionar en el gráfico"):
            assert texto in botones and "boton-discreto" in botones[texto]._classes
        nodo = vista.grafica
        vista.expresion.set_value("x^3 - x - 2")
        vista.x0.set_value("1.5")
        await vista.previa.actualizar()
        vista.previa.ajustar_intervalo()
        await vista.previa.tarea
        vista.seleccion_grafico.iniciar()
        vista.seleccion_grafico.campos[0].set_value("1.2")
        vista.seleccion_grafico.confirmar()
        vista.seleccion_grafico.iniciar()
        vista.seleccion_grafico.cancelar(devolver_foco=True)
        vista.previa.restablecer_vista()
        assert vista.grafica is nodo
        assert [el for el in cliente.elements.values() if isinstance(el, Plotly)] == [nodo]

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", _comprobar))


def test_ajustar_al_intervalo_newton_secante_y_tras_zoom(monkeypatch):
    """Encuadra semillas de Newton y Secante tras zoom sin mutar captura ni resultado."""
    async def _comprobar(vista, _):
        vista.expresion.set_value("x^3 - x - 2")
        vista.x0.set_value("1.5")
        await vista.previa.actualizar()
        vista.calcular()
        res_newton = vista.ultimo_resultado
        _relayout(vista.previa, **{"xaxis.range": [-50, 50]})
        await vista.previa.tarea
        vista.previa.ajustar_intervalo()
        await vista.previa.tarea
        rango_n = tuple(vista.grafica.figure.layout.xaxis.range)
        assert math.isclose(rango_n[0], 1.44, rel_tol=1e-9) and math.isclose(rango_n[1], 1.56, rel_tol=1e-9)
        assert vista.x0.value == "1.5" and vista.ultimo_resultado is res_newton

        vista.metodo.set_value("secante")
        vista.x0.set_value("3")
        vista.x1.set_value("1")
        vista.calcular()
        res_sec = vista.ultimo_resultado
        _relayout(vista.previa, **{"xaxis.range": [-20, 20]})
        await vista.previa.tarea
        vista.previa.ajustar_intervalo()
        await vista.previa.tarea
        assert tuple(vista.grafica.figure.layout.xaxis.range) == (1.0, 3.0)
        assert vista.x0.value == "3" and vista.x1.value == "1" and vista.ultimo_resultado is res_sec

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", _comprobar))


@pytest.mark.parametrize("metodo,x0,x1", [
    ("newton", "", ""), ("newton", "nan", ""), ("newton", "1e20", ""),
    ("secante", "2", ""), ("secante", "2", "2.0"),
    ("secante", "-1e308", "1e308"), ("secante", "1", "9" * 65),
])
def test_ajustar_intervalo_rechaza_entradas_invalidas_y_conserva_encuadre(monkeypatch, metodo, x0, x1):
    """Comunica un error orientativo y conserva el encuadre si las semillas no son válidas."""
    async def _comprobar(vista, _):
        vista.expresion.set_value("x^2 - 2")
        await vista.previa.actualizar()
        _relayout(vista.previa, **{"xaxis.range": [-5, 5]})
        await vista.previa.tarea
        vista.metodo.set_value(metodo)
        vista.x0.set_value(x0)
        vista.x1.set_value(x1)
        vista.previa.ajustar_intervalo()
        assert vista.previa.estado.text
        assert tuple(vista.grafica.figure.layout.xaxis.range) == (-5, 5)

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", _comprobar))


def test_seleccion_newton_puntero_y_teclado_sin_cambio_de_signo(monkeypatch):
    """Newton usa un solo campo, admite f(x) > 0, filtra no finitos y confirma sin calcular."""
    async def _comprobar(vista, _):
        focos = []
        monkeypatch.setattr(vista.x0, "run_method", lambda metodo, *a: focos.append(metodo))
        vista.expresion.set_value("x^2 + 1")
        await vista.previa.actualizar()
        sel = vista.seleccion_grafico
        sel.iniciar()
        assert not sel.campos[1].visible
        assert [c._props.get("data-simbolos") for c in sel.campos] == ["real", "real"]

        sel._marcar(SimpleNamespace(args=_evento_muestra(vista.previa, 120)))
        abscisa = vista.previa.respuesta["muestra"]["x"][120]
        assert sel.campos[0].value == str(abscisa) and vista.x0.value == ""
        assert any(t.name == "Puntos del borrador" for t in vista.grafica.figure.data)
        sel.confirmar()
        assert vista.x0.value == str(abscisa) and vista.ultimo_resultado is None and not sel.activa
        assert not any(t.name == "Puntos del borrador" for t in vista.grafica.figure.data)
        assert focos[-1] == "focus"

        sel.iniciar()
        sel.campos[0].set_value("nan")
        assert vista.previa.puntos_borrador == []
        sel.campos[0].set_value("1.25")
        assert vista.previa.puntos_borrador == [1.25]
        sel.confirmar()
        assert vista.x0.value == "1.25"

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", _comprobar))


def test_seleccion_secante_conserva_orden_tercer_clic_y_rechaza_invalidas(monkeypatch):
    """Secante conserva el orden x0 -> x1, reinicia al tercer clic y valida antes de copiar."""
    async def _comprobar(vista, _):
        vista.metodo.set_value("secante")
        vista.expresion.set_value("x^2 + 1")
        vista.x0.set_value("0")
        vista.x1.set_value("1")
        await vista.previa.actualizar()
        vista.calcular()
        prev_res = vista.ultimo_resultado
        sel = vista.seleccion_grafico
        sel.iniciar()
        assert sel.campos[1].visible
        sel._marcar(SimpleNamespace(args=_evento_muestra(vista.previa, 150)))
        sel._marcar(SimpleNamespace(args=_evento_muestra(vista.previa, 110)))
        sel._marcar(SimpleNamespace(args=_evento_muestra(vista.previa, 160)))
        assert sel.campos[0].value == str(vista.previa.respuesta["muestra"]["x"][160]) and sel.campos[1].value == ""
        sel._marcar(SimpleNamespace(args=_evento_muestra(vista.previa, 110)))
        assert float(sel.campos[0].value) > float(sel.campos[1].value)
        sel.campos[1].set_value(sel.campos[0].value)
        sel.confirmar()
        assert sel.activa and sel.estado.text and vista.ultimo_resultado is prev_res
        sel.campos[0].set_value("2.5")
        sel.campos[1].set_value("1.0")
        sel.confirmar()
        assert vista.x0.value == "2.5" and vista.x1.value == "1.0" and vista.ultimo_resultado is None

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", _comprobar))


def test_cancelar_escape_foco_y_eventos_obsoletos(monkeypatch):
    """Descarta eventos manipulados u obsoletos y devuelve el foco al botón al cancelar o pulsar Escape."""
    async def _comprobar(vista, _):
        llamadas = []
        vista.expresion.set_value("x^2 - 2")
        await vista.previa.actualizar()
        sel = vista.seleccion_grafico
        monkeypatch.setattr(sel.inicio.client, "run_javascript", lambda js, **kw: llamadas.append(js))
        obsoleto = _evento_muestra(vista.previa, 100)
        sel.iniciar()
        sel._marcar(SimpleNamespace(args={"points": [{**obsoleto["points"][0], "curveNumber": 1}]}))
        sel._marcar(SimpleNamespace(args={"points": [{**obsoleto["points"][0], "customdata": "vieja"}]}))
        assert sel.campos[0].value == ""
        sel.cancelar(devolver_foco=True)
        assert llamadas[-1] == f"document.getElementById('{sel.inicio.html_id}')?.focus()"
        assert not sel.activa and not sel.region.visible and vista.previa.puntos_borrador == []
        sel.iniciar()
        sel._marcar(SimpleNamespace(args=obsoleto))
        assert sel.campos[0].value == ""
        await vista.previa.actualizar()
        sel._marcar(SimpleNamespace(args=obsoleto))
        assert sel.campos[0].value == ""
        escape = next(ev for ev in sel.region._event_listeners.values() if ev.type == "keydown.escape")
        escape.handler()
        assert not sel.activa and not sel.region.visible
        assert llamadas[-1] == f"document.getElementById('{sel.inicio.html_id}')?.focus()"

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", _comprobar))


def test_revocacion_borrador_por_edicion_metodo_limpieza_restauracion_y_cierre(monkeypatch):
    """El borrador se revoca al editar función, cambiar método, limpiar, restaurar o cerrar."""
    async def _comprobar(vista, _):
        sel = vista.seleccion_grafico
        acciones = (
            lambda: vista.expresion.set_value("x^2 - 1"),
            lambda: vista.metodo.set_value("secante"),
            vista.limpiar_todo,
            lambda: vista.restaurar_captura({"metodo": "newton", "expresion": "x^2 - 2", "x0": "1"}),
            vista.previa.cerrar,
        )
        for accion in acciones:
            sel.iniciar()
            assert sel.activa and sel.region.visible
            accion()
            assert not sel.activa and not sel.region.visible

    asyncio.run(construir_pagina(monkeypatch, "metodos_abiertos", _comprobar))


@pytest.mark.parametrize("comprobar", [
    reglas.test_limites_tamanio_y_complejidad,
    reglas.test_docstrings_publicos,
    reglas.test_identificadores_idioma_y_ascii,
    reglas.test_comentarios_y_textos_limpios,
    reglas.test_reglas_python_frontend,
])
def test_modulos_controles_grafica_cumplen_reglas(monkeypatch, comprobar):
    """Audita todos los archivos nuevos y modificados contra las reglas del repositorio."""
    monkeypatch.setattr(reglas, "RUTAS_AUDITADAS", _RUTAS_FASE)
    comprobar()
