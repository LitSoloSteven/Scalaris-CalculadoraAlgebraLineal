"""Datos de entrada de inversa reutilizables entre contexto y señales."""
from typing import Any
from src.ai.contexto.contexto import describir_matriz, sanear_cadena_usuario
from src.ai.huellas import calcular_huella
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import construir_captura_inversa
from src.frontend.controladores.compartido.sesion.memo_captura import reutilizar_captura
from src.frontend.presentacion.sugerencias import primera_celda_invalida


def metodo_captura_vista(vista: Any) -> str | None:
    """Obtiene el método seleccionado en la vista si expone selector o método activo."""
    metodo_actual = getattr(vista, 'metodo_actual', None)
    if callable(metodo_actual):
        return metodo_actual()
    selector = getattr(vista, 'selector_metodo', None)
    if selector is not None:
        return selector.value
    return None


def _clave(vista: Any) -> tuple:
    panel = vista.panel_matriz_cuadrada
    metodo = metodo_captura_vista(vista)
    if metodo is not None:
        return id(panel), panel.dimension, metodo
    return id(panel), panel.dimension


def describir_captura(vista: Any) -> tuple[dict, str]:
    """Devuelve descriptor y huella de los datos de la revisión; no expone controles."""
    def _construir():
        panel = vista.panel_matriz_cuadrada
        datos = panel.obtener_datos_matriz()
        descripcion = describir_matriz([[sanear_cadena_usuario(valor or '', 32) for valor in fila] for fila in datos])
        metodo = metodo_captura_vista(vista)
        fuente_huella = (
            construir_captura_inversa(panel.dimension, datos, metodo)
            if metodo is not None
            else {'datos': datos}
        )
        return descripcion, calcular_huella(fuente_huella)
    return reutilizar_captura(vista, 'descripcion', _clave(vista), _construir)


def localizar_invalida(vista: Any) -> Any:
    """Devuelve la primera celda inválida mediante el validador de dominio existente."""
    def _construir():
        datos = vista.panel_matriz_cuadrada.obtener_datos_matriz()
        elementos = [(f'A[{fila+1},{columna+1}]', valor, (fila, columna))
                     for fila, valores in enumerate(datos) for columna, valor in enumerate(valores)]
        return primera_celda_invalida(elementos)
    return reutilizar_captura(vista, 'invalida', _clave(vista), _construir)
