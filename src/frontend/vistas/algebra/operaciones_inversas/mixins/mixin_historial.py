"""Tarjetas y restauracion del historial de matrices inversas."""
from __future__ import annotations

import logging
from src.frontend.componentes.aplicacion.base.sonido import notificar
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    METODO_GAUSS_JORDAN,
    validar_metodo_inversa,
)
from src.frontend.controladores.compartido.sesion.sesion_matricial import actualizar_contexto
from src.frontend.vistas.compartido.mixin_sesion_matricial import MixinSesionMatricial

registro = logging.getLogger(__name__)


class MixinHistorialOperacionesInversas(MixinSesionMatricial):
    """Maneja el registro, visualización y restauración del historial de matrices invertidas."""

    def _restaurar_historial(self, elemento: dict):
        """Restaura matriz y método de un cálculo guardado sin volver a calcular."""
        try:
            metodo_valido, _ = validar_metodo_inversa(elemento.get('metodo'))
            metodo_destino = metodo_valido or METODO_GAUSS_JORDAN
            self.panel_matriz_cuadrada.cargar_matriz(elemento['datos'], conservar_ceros=True)
            if callable(getattr(self, 'seleccionar_metodo', None)):
                self.seleccionar_metodo(metodo_destino)
            if hasattr(self, 'restablecer_resultados'):
                self.restablecer_resultados()
            if getattr(self, 'panel_ia', None):
                self.panel_ia.limpiar_foco_explicacion()
            actualizar_contexto(self)
            notificar('Matriz restaurada', type='positive')
        except Exception:
            registro.exception("Error al restaurar la matriz del historial")
            notificar('No se pudo restaurar la matriz. Inténtalo de nuevo.', type='negative')
