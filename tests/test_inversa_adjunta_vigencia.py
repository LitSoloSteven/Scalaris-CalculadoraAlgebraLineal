"""Pruebas de vigencia, carreras deterministas y revocación en Matriz inversa."""
import asyncio
from unittest.mock import Mock

import pytest
from nicegui import run, ui

from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    METODO_ADJUNTA,
    METODO_GAUSS_JORDAN,
    procesar_captura_inversa,
)
from tests.comun_construccion_vistas import construir_pagina


def _instalar_barrera_primer_llamado(monkeypatch):
    iniciado, liberar = asyncio.Event(), asyncio.Event()
    llamadas = 0

    async def _trabajador(funcion, *argumentos):
        """Retiene la primera invocación hasta liberar la barrera."""
        nonlocal llamadas
        llamadas += 1
        if llamadas == 1:
            iniciado.set()
            await liberar.wait()
        return funcion(*argumentos)

    monkeypatch.setattr(run, "io_bound", _trabajador)
    return iniciado, liberar


@pytest.mark.parametrize(
    "primero,segundo",
    [(METODO_ADJUNTA, METODO_GAUSS_JORDAN), (METODO_GAUSS_JORDAN, METODO_ADJUNTA)],
)
def test_respuestas_fuera_de_orden_entre_metodos(monkeypatch, primero, segundo):
    """La solicitud más reciente gana aunque la anterior termine después."""
    async def comprobar(vista, _cliente):
        """Retiene la primera solicitud con barrera y ejecuta la segunda antes de liberarla."""
        vista.panel_matriz_cuadrada.cargar_matriz([["1", "2"], ["3", "4"]])
        vista.seleccionar_metodo(primero)
        iniciado, liberar = _instalar_barrera_primer_llamado(monkeypatch)
        boton = ui.button("Calcular")
        tarea_vieja = asyncio.create_task(vista.calcular(boton))
        await iniciado.wait()

        vista.seleccionar_metodo(segundo)
        await vista.calcular(boton)
        resultado_vigente = vista.ultimo_resultado
        assert resultado_vigente["metodo"] == segundo
        assert len(vista.historial) == 1

        liberar.set()
        await tarea_vieja
        assert vista.ultimo_resultado is resultado_vigente
        assert len(vista.historial) == 1
        assert boton._props["loading"] == "false"

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


@pytest.mark.parametrize("tipo_aba", ["edicion", "metodo"])
def test_aba_durante_calculo_descarta_respuesta(monkeypatch, tipo_aba):
    """Volver al mismo valor o método mientras trabaja no valida la respuesta en curso."""
    async def comprobar(vista, _cliente):
        """Aplica A->B->A durante el cálculo y verifica que no publique resultado."""
        vista.panel_matriz_cuadrada.cargar_matriz([["2"]])
        vista.seleccionar_metodo(METODO_ADJUNTA)
        iniciado, liberar = _instalar_barrera_primer_llamado(monkeypatch)
        tarea = asyncio.create_task(vista.calcular(ui.button("Calcular")))
        await iniciado.wait()

        if tipo_aba == "edicion":
            vista.panel_matriz_cuadrada.celdas[0][0].set_value("3")
            vista.panel_matriz_cuadrada.celdas[0][0].set_value("2")
        else:
            vista.seleccionar_metodo(METODO_GAUSS_JORDAN)
            vista.seleccionar_metodo(METODO_ADJUNTA)

        liberar.set()
        await tarea
        assert vista.ultimo_resultado is None
        assert not vista.historial

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def _manejador_click(boton):
    return next(ev.handler for ev in boton._event_listeners.values() if ev.type == "click")


def _capturar_controles_derivados(vista):
    desc = list(vista.contenedor_resultados.descendants())
    boton_copiar = next(el for el in desc if isinstance(el, ui.button) and el.text == "Copiar resultado")
    boton_sistemas = next(el for el in desc if isinstance(el, ui.button) and el.text == "Resolver A·x = b con esta A")
    boton_destino = next(el for el in desc if el._props.get("data-destino-matriz") == "determinantes")
    return {
        "botones": (boton_copiar, boton_sistemas, boton_destino),
        "pulsadores": (_manejador_click(boton_copiar), _manejador_click(boton_sistemas), _manejador_click(boton_destino)),
        "al_explicar": vista.reproductor_pasos.al_explicar,
        "paso": vista.reproductor_pasos.pasos[0],
        "temporizador": vista.reproductor_pasos.temporizador,
    }


async def _verificar_bloqueo_acciones(vista, controles, llamadas_js, destinos, disparar):
    llamadas_js.clear()
    for pulsar in controles["pulsadores"]:
        pulsar(None)
    await asyncio.sleep(0)
    controles["al_explicar"](controles["paso"])
    assert not any("clipboard.writeText" in c for c in llamadas_js) and destinos == []
    disparar.assert_not_called()
    assert vista.obtener_contexto_ia().resultado is None and vista.obtener_senales_ia().estado == "sin_resultado"


@pytest.mark.parametrize("accion_revocacion", ["aba_celda", "cambio_metodo"])
def test_acciones_derivadas_se_invalidan_tras_editar_o_cambiar_metodo(monkeypatch, accion_revocacion):
    """Copia, transferencia, Glosa y PDF quedan bloqueados tras A->B->A o cambio de método."""
    llamadas_js, destinos = [], []
    monkeypatch.setattr(ui.navigate, "to", destinos.append)

    async def comprobar(vista, _cliente):
        """Verifica acciones vigentes y luego confirma bloqueo total tras invalidar."""
        vista.panel_matriz_cuadrada.cargar_matriz([["2", "0"], ["0", "3"]])
        vista.seleccionar_metodo(METODO_ADJUNTA)
        await vista.calcular(ui.button("Calcular"))
        resultado = vista.ultimo_resultado
        control_pdf = vista.actualizar_exportacion_pdf.__self__
        testigo = control_pdf.enlace.testigo()
        controles = _capturar_controles_derivados(vista)
        disparar = Mock()
        monkeypatch.setattr(ui, "run_javascript", lambda codigo, **_kw: llamadas_js.append(codigo) or True)
        monkeypatch.setattr(vista.panel_ia, "disparar_explicacion_paso", disparar)

        assert control_pdf.enlace.vigente(resultado)
        assert vista.obtener_contexto_ia().resultado["metodo"] == METODO_ADJUNTA
        assert vista.obtener_senales_ia().estado == "exito"

        if accion_revocacion == "aba_celda":
            vista.panel_matriz_cuadrada.celdas[0][0].set_value("5")
            vista.panel_matriz_cuadrada.celdas[0][0].set_value("2")
        else:
            vista.seleccionar_metodo(METODO_GAUSS_JORDAN)
            assert all(boton.is_deleted for boton in controles["botones"])
            assert controles["temporizador"].is_deleted and not controles["temporizador"].active

        assert not control_pdf.enlace.comprobar(testigo, resultado)
        await _verificar_bloqueo_acciones(vista, controles, llamadas_js, destinos, disparar)

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


@pytest.mark.parametrize(
    "accion",
    ["limpiar", "redimensionar", "restaurar", "transferir", "desmontar"],
)
def test_acciones_de_sesion_revocan_calculo_pendiente(monkeypatch, accion):
    """Limpiar, redimensionar, restaurar historial, transferir o desmontar revocan respuestas."""
    async def comprobar(vista, _cliente):
        """Dispara cada evento mientras el trabajador espera y exige descartar la respuesta."""
        vista.panel_matriz_cuadrada.cargar_matriz([["1", "0"], ["0", "1"]])
        vista.seleccionar_metodo(METODO_ADJUNTA)
        iniciado, liberar = _instalar_barrera_primer_llamado(monkeypatch)
        tarea = asyncio.create_task(vista.calcular(ui.button("Calcular")))
        await iniciado.wait()

        if accion == "limpiar":
            vista.limpiar_todo()
        elif accion == "redimensionar":
            vista.panel_matriz_cuadrada._aplicar_dimension(3)
        elif accion == "restaurar":
            vista._restaurar_historial({"datos": [["4"]], "metodo": METODO_GAUSS_JORDAN})
        elif accion == "transferir":
            vista._cargar_desde_transferencia([["5"]])
        else:
            vista._desmontar_sesion()

        liberar.set()
        await tarea
        assert vista.ultimo_resultado is None
        assert not vista.historial

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))


def test_trabajador_directo_no_recalcula_al_cambiar_metodo(monkeypatch):
    """Cambiar de método después de calcular no invoca procesamiento alguno."""
    async def comprobar(vista, _cliente):
        """Cuenta invocaciones reales al controlador antes y después de cambiar de método."""
        llamadas = []

        def _espia(dim, celdas, metodo):
            """Registra cada invocación al procesamiento real."""
            llamadas.append((dim, metodo))
            return procesar_captura_inversa(dim, celdas, metodo)

        monkeypatch.setattr(
            "src.frontend.vistas.algebra.operaciones_inversas.mixins.mixin_resultados.procesar_captura_inversa",
            _espia,
        )
        vista.panel_matriz_cuadrada.cargar_matriz([["2"]])
        await vista.calcular(ui.button("Calcular"))
        assert len(llamadas) == 1
        vista.seleccionar_metodo(METODO_ADJUNTA)
        vista.seleccionar_metodo(METODO_GAUSS_JORDAN)
        assert len(llamadas) == 1

    asyncio.run(construir_pagina(monkeypatch, "inversa", comprobar))
