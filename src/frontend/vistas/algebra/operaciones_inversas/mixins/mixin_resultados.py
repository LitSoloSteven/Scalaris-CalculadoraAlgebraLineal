"""Coordinacion del calculo y estados de la matriz inversa."""
from __future__ import annotations

from nicegui import run, ui
from src.ai.huellas import calcular_huella
from src.frontend.controladores.algebra.operaciones_inversas.calculo.metodos import (
    METODO_GAUSS_JORDAN,
    procesar_captura_inversa,
)
from src.frontend.controladores.algebra.operaciones_inversas.contexto.presentacion import preparar_opciones_inversa
from src.frontend.controladores.compartido.sesion.sesion_matricial import (
    actualizar_contexto,
    calculo_sigue_vigente,
    captura_sigue_vigente,
    invalidar_resultado,
    notificar_edicion,
)
from src.frontend.vistas.algebra.operaciones_inversas.piezas._tarjeta_inversa import (
    renderizar_resultado_inversa,
)
from src.frontend.vistas.algebra.operaciones_inversas.piezas._vista_previa_inversa import actualizar_vista_previa


class MixinResultadosOperacionesInversas:
    """Maneja vista previa en vivo, vigencia por método, resolución y presentación de la inversa."""

    async def _actualizar_vista_previa(self):
        """Genera y renderiza la vista previa de la matriz en MathJax."""
        await actualizar_vista_previa(self)

    def resultado_sigue_vigente(self, resultado: dict | None) -> bool:
        """Comprueba que el resultado pertenece al cálculo, revisión y método vigentes."""
        if resultado is None or self.contenedor_resultados is None or self.contenedor_resultados.is_deleted:
            return False
        if self.ultimo_resultado is not resultado:
            return False
        if getattr(self, '_revision_resultado', None) != getattr(self, '_revision_captura', 0):
            return False
        return self._huella_resultado == calcular_huella(self.obtener_captura_canonica())

    def restablecer_resultados(self):
        """Restaura el estado inicial y estado vacio de la tarjeta de resultados."""
        if not self.contenedor_resultados:
            return
        self._revision_resultado = None
        self._aviso_resultado_obsoleto = None
        invalidar_resultado(self)
        self.contenedor_resultados.clear()
        self.contenedor_resultados.classes(remove='sesion-obsoleta')
        self.contenedor_resultados.classes(
            remove='items-start justify-start',
            add='items-center justify-center',
        )
        with self.contenedor_resultados:
            ui.icon('flip', size='4rem').classes('texto-marcador mb-4')
            ui.label('Listo para invertir').classes('text-xl font-bold texto-principal')
            ui.label(
                'Ingresa una matriz cuadrada y presiona Calcular inversa'
            ).classes('text-sm texto-secundario mt-2 text-center')

    def _al_cambiar_metodo(self, _evento=None) -> None:
        """Invalida el resultado y revoca respuestas pendientes conservando la matriz."""
        self.restablecer_resultados()
        if getattr(self, 'panel_ia', None):
            self.panel_ia.limpiar_foco_explicacion()
        transferencia = getattr(self, 'contenedor_transferencia', None)
        if transferencia is not None and not transferencia.is_deleted:
            transferencia.clear()
        actualizar_contexto(self)

    def _al_cambiar_matriz(self):
        """Actualiza la vista previa, invalida el resultado y notifica al contexto."""
        notificar_edicion(self)
        self._programar_vista_previa()
        habia_resultado = self.ultimo_resultado is not None
        if self.reproductor_pasos is not None:
            self.reproductor_pasos.detener()
            self.reproductor_pasos = None
        self.ultimo_resultado = None
        self._huella_resultado = None
        self._revision_resultado = None
        if getattr(self, 'panel_ia', None):
            self.panel_ia.limpiar_foco_explicacion()
        if habia_resultado and self.contenedor_resultados and not self.contenedor_resultados.is_deleted:
            self.contenedor_resultados.classes(add='sesion-obsoleta')
            aviso = getattr(self, '_aviso_resultado_obsoleto', None)
            if aviso is None or aviso.is_deleted:
                with self.contenedor_resultados:
                    self._aviso_resultado_obsoleto = ui.label(
                        'Resultado anterior. Los datos cambiaron; pulsa Calcular inversa para actualizarlo.'
                    ).classes('texto-advertencia text-sm').props('role="status"')
        actualizar_contexto(self)

    def limpiar_todo(self) -> None:
        """Limpia la matriz, invalida resultado y huella, y actualiza el contexto."""
        self._revision_resultado = None
        invalidar_resultado(self)
        self.panel_matriz_cuadrada.limpiar()
        self.restablecer_resultados()
        if getattr(self, 'panel_ia', None):
            self.panel_ia.limpiar_foco_explicacion()
        actualizar_contexto(self)

    def _mostrar_aviso_matriz_vacia(self) -> None:
        """Notifica que la matriz está vacía antes de calcular."""
        self.contenedor_resultados.clear()
        self.contenedor_resultados.style('opacity: 1;')
        self.contenedor_resultados.classes(
            remove='items-center justify-center', add='items-start justify-start'
        )
        with (
            self.contenedor_resultados,
            ui.row().classes('items-center gap-2 px-4 py-2 distintivo-advertencia mb-4 w-fit'),
        ):
            ui.icon('warning', size='sm')
            ui.label('Ingresa al menos un valor antes de calcular.').classes('font-bold')

    async def _confirmar_calculo_grande(self, dimension: int) -> bool:
        """Muestra diálogo de confirmación si la dimensión es grande."""
        with ui.dialog() as dialogo, ui.card().classes('panel-tarjeta no-shadow p-6 sesion-dialogo'):
            ui.label('Confirmar cálculo').classes('text-xl font-bold mb-3')
            ui.label(
                f'Una dimensión n={dimension} ({dimension}×{dimension}) puede tardar unos segundos y consumir bastante memoria. '
                f'¿Deseas continuar?'
            ).classes('text-sm texto-secundario mb-6')
            with ui.row().classes('w-full justify-end gap-3'):
                ui.button('Cancelar', on_click=lambda: dialogo.submit(False), color=None).classes('boton-discreto px-4').props('ripple=false')
                ui.button('Continuar', on_click=lambda: dialogo.submit(True), color=None).classes('boton-principal px-4').props('ripple=false')
        return bool(await dialogo)

    def _mostrar_carga_calculo(self, dimension: int, metodo: str) -> None:
        """Renderiza el estado de carga y mensaje explicativo según n y método."""
        self.contenedor_resultados.clear()
        self.contenedor_resultados.style('opacity: 1;')
        self.contenedor_resultados.classes(
            remove='items-start justify-start', add='items-center justify-center'
        )
        with self.contenedor_resultados:
            ui.spinner(size='3rem').classes('texto-acento mb-4')
            mensaje_calculo = 'Calculando inversa...'
            if metodo == METODO_GAUSS_JORDAN and preparar_opciones_inversa(dimension)['confirmar']:
                mensaje_calculo += ' (matrices grandes pueden tardar)'
            ui.label(mensaje_calculo).classes('texto-secundario font-semibold')

    def _finalizar_exito_calculo(self, resultado: dict, captura: dict) -> None:
        """Actualiza historial, scripts cliente y contexto IA tras cálculo exitoso."""
        if resultado.get("estado") in ("EXITO", "SINGULAR"):
            self._agregar_a_historial({
                'datos': captura['celdas'],
                'dimension': captura['dimension'],
                'metodo': captura['metodo'],
                'estado': resultado["estado"],
                'determinante': resultado.get("determinante_texto"),
            })

        ui.run_javascript('if(window.scalaris && window.scalaris.renderizarMathJax) window.scalaris.renderizarMathJax();')
        actualizar_contexto(self)

    async def _confirmar_si_es_necesario(self, captura: dict) -> bool:
        if captura['metodo'] == METODO_GAUSS_JORDAN and preparar_opciones_inversa(captura['dimension'])['confirmar']:
            return await self._confirmar_calculo_grande(captura['dimension'])
        return True

    def _iniciar_solicitud_calculo(self, emisor) -> tuple[int, int, dict, str]:
        self._revision_resultado = None
        invalidar_resultado(self)
        solicitud = self._identificador_calculo
        revision = self._revision_captura
        captura = self.obtener_captura_canonica()
        huella = calcular_huella(captura)
        self._activar_carga(emisor, solicitud)
        self._mostrar_carga_calculo(captura['dimension'], captura['metodo'])
        return solicitud, revision, captura, huella

    def _mostrar_aviso_captura_modificada(self) -> None:
        self.contenedor_resultados.clear()
        with self.contenedor_resultados:
            ui.label('Los datos cambiaron. Presiona Calcular inversa de nuevo.').classes('texto-secundario')

    def _publicar_resultado_calculo(
        self, resultado: dict, captura: dict, revision: int, huella: str
    ) -> None:
        self.ultimo_resultado = resultado
        self._huella_resultado = huella
        self._revision_resultado = revision
        self.contenedor_resultados.classes(remove='sesion-obsoleta')
        renderizar_resultado_inversa(self, resultado, captura['celdas'])
        self._finalizar_exito_calculo(resultado, captura)

    async def calcular(self, emisor):
        """Calcula una captura estable y descarta respuestas tras edición o cambio de método."""
        if self.panel_matriz_cuadrada.esta_vacio():
            self._mostrar_aviso_matriz_vacia()
            return
        captura_inicial = self.obtener_captura_canonica()
        if not await self._confirmar_si_es_necesario(captura_inicial) or not self._puede_actualizar_resultados(emisor):
            return
        solicitud, revision, captura, huella = self._iniciar_solicitud_calculo(emisor)
        try:
            resultado = await run.io_bound(
                procesar_captura_inversa, captura['dimension'], captura['celdas'], captura['metodo']
            )
            if self.contenedor_resultados.is_deleted or not calculo_sigue_vigente(self, solicitud):
                return
            if not captura_sigue_vigente(self, revision, huella, self.obtener_captura_canonica()):
                self._mostrar_aviso_captura_modificada()
                return
            self._publicar_resultado_calculo(resultado, captura, revision, huella)
        except Exception as error:
            if calculo_sigue_vigente(self, solicitud):
                self._mostrar_error_inesperado(error)
        finally:
            self._finalizar_carga(emisor, solicitud)
