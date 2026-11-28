"""Vista previa con antirrebote, remuestreo dinámico de cámara y muestreo fuera de UI."""
import asyncio
import logging
from collections.abc import Callable

from nicegui import ui

from src.frontend.controladores.compartido.sesion.actualizacion_cancelable import (
    cancelar_actualizacion,
    programar_actualizacion,
)
from src.frontend.controladores.raices.compartido.ejecucion.coordinacion_trabajos_raices import (
    CoordinadorTrabajosRaices,
)
from src.frontend.controladores.raices.compartido.exploracion.vista_previa_raices import preparar_vista_previa
from src.frontend.controladores.raices.compartido.formato.rango_exploracion_raices import (
    RANGO_GRAFICA_DEFECTO,
    interpretar_relayout_x,
)
from src.frontend.nucleo.constantes import ANTIRREBOTE_VISTA_PREVIA_SEGUNDOS
from .encuadre import encuadre_semillas
from .figura_base import crear_figura_vacia

_registro = logging.getLogger(__name__)
_MENSAJE_INICIAL = "Escribe una función para ver su gráfica previa."


def _montar_panel_vista_previa(panel) -> None:
    """Construye la cabecera con controles de encuadre, el estado y el nodo Plotly."""
    with ui.row().classes("w-full items-center justify-between gap-2 flex-wrap"):
        panel.titulo = ui.label("Gráfica previa").classes("text-xl font-semibold texto-principal")
        with ui.row().classes("items-center gap-2 flex-wrap"):
            panel.ajuste = ui.button("Ajustar al intervalo", color=None, on_click=panel.ajustar_intervalo).classes(
                "boton-discreto").props("ripple=false")
            panel.restablecer = ui.button("Restablecer vista", color=None, on_click=panel.restablecer_vista).classes(
                "boton-discreto").props("ripple=false")
    panel.estado = ui.label(_MENSAJE_INICIAL).classes(
        "texto-secundario").props("role=status aria-live=polite aria-busy=false")
    with ui.element("div").classes("metodos-raices-grafica-superficie metodos-abiertos-grafica-superficie"):
        panel.grafica = ui.plotly(crear_figura_vacia()).classes("metodos-abiertos-grafica w-full").props(
            'role=img aria-label="Gráfica previa de la función con las aproximaciones del método"')
    panel.grafica.on("plotly_afterplot", js_handler="() => window.scalaris?.sincronizarTemaPlotly?.()")
    panel.grafica.on("plotly_relayout", panel._encuadrar, js_handler=(
        f"datos => emit({{...datos, identidad: document.getElementById('{panel.grafica.html_id}')?.layout?.meta}})"
    ))
    ui.context.client.on_disconnect(panel.cerrar)
    ui.context.client.on_delete(panel.cerrar)
    ui.context.client.on_connect(panel.reabrir)


def _muestra_cubre_rango(respuesta: dict | None, rango: tuple[float, float]) -> bool:
    if not respuesta or respuesta.get("estado") != "EXITO":
        return False
    entrada = respuesta.get("entrada") or {}
    inicio, fin = entrada.get("extremo_izquierdo"), entrada.get("extremo_derecho")
    return inicio is not None and fin is not None and inicio <= rango[0] and fin >= rango[1]


def _muestra_coincide_rango(respuesta: dict | None, rango: tuple[float, float]) -> bool:
    if not respuesta or respuesta.get("estado") != "EXITO":
        return False
    entrada = respuesta.get("entrada") or {}
    return entrada.get("extremo_izquierdo") == rango[0] and entrada.get("extremo_derecho") == rango[1]


def _encuadrar_panel(panel, evento) -> None:
    datos = getattr(evento, "args", None)
    if not panel.disponible() or not isinstance(datos, dict) or datos.get("identidad") != panel.identidad:
        return
    relayout = interpretar_relayout_x(datos, panel._rango_base)
    if relayout is None:
        return
    if relayout["tipo"] == "invalido":
        panel.estado.set_text(relayout["mensaje"])
    elif relayout["tipo"] == "restablecer":
        panel.restablecer_vista()
    elif relayout["rango"] != panel.rango_activo:
        panel._rango_camara = relayout["rango"]
        panel._programar_muestreo(limpiar_previa=False)


class PanelVistaPrevia:
    """Conserva el nodo Plotly y remuestrea sobre el rango visible vigente."""

    def __init__(
        self,
        obtener_expresion: Callable[[], str],
        actualizar_figura: Callable[[], None],
        obtener_semillas: Callable[[], tuple[str, object, object]] | None = None,
    ):
        self._obtener_expresion = obtener_expresion
        self._actualizar_figura = actualizar_figura
        self._obtener_semillas = obtener_semillas
        self.coordinador = CoordinadorTrabajosRaices(preparar_vista_previa)
        self.respuesta = self.tarea = self.titulo = self.ajuste = self.restablecer = None
        self._rango_base = RANGO_GRAFICA_DEFECTO
        self._rango_camara = self._cancelar_seleccion = None
        self._revision = self._revision_ejercicio = self._revision_muestra = 0
        self._revision_seleccion = self._reencuadres = 0
        self._puntos_borrador: list[float] = []
        self._cerrado = False

    @property
    def identidad(self) -> str:
        """Identifica la muestra y estado de selección vigentes frente a eventos tardíos."""
        return f"{self._revision_ejercicio}:{self._revision_muestra}:{self._revision_seleccion}"

    @property
    def rango_activo(self) -> tuple[float, float]:
        """Devuelve el rango visible de la cámara o el rango base del ejercicio."""
        return self._rango_camara if self._rango_camara is not None else self._rango_base

    @property
    def rango_camara(self) -> tuple[float, float] | None:
        """Devuelve el encuadre manual solicitado por la persona usuaria, si existe."""
        return self._rango_camara

    @property
    def revision_vista(self) -> str:
        """Mantiene la revisión de cámara estable al remuestrear y la cambia al restablecer."""
        return f"metodos-abiertos:{self._revision_ejercicio}:{self._reencuadres}"

    @property
    def puntos_borrador(self) -> list[float]:
        """Devuelve las abscisas activas del borrador de selección."""
        return list(self._puntos_borrador)

    def construir(self) -> None:
        """Monta la cabecera, el estado accesible y el nodo Plotly persistente."""
        _montar_panel_vista_previa(self)

    def vincular_seleccion(self, cancelar: Callable[[], None]) -> None:
        """Registra la cancelación del borrador para revocarlo ante cambios de contexto."""
        self._cancelar_seleccion = cancelar

    def establecer_titulo(self, texto: str) -> None:
        """Actualiza el encabezado de la gráfica sin reconstruir el nodo Plotly."""
        if self.titulo is not None and not self.titulo.is_deleted:
            self.titulo.set_text(texto)

    def reiniciar_encuadre(self) -> None:
        """Restaura el rango inicial tras editar la expresión o limpiar la captura."""
        self._rango_base = RANGO_GRAFICA_DEFECTO
        self._rango_camara = None
        self._revision_ejercicio += 1
        self._reencuadres += 1

    def ajustar_intervalo(self) -> None:
        """Encuadra las semillas capturadas sin modificarlas ni ejecutar el método."""
        if not self.disponible() or self._obtener_semillas is None:
            return
        try:
            rango = encuadre_semillas(*self._obtener_semillas())
        except ValueError as error:
            self.estado.set_text(str(error))
            return
        self._rango_camara = rango
        self._reencuadres += 1
        self._actualizar_figura()
        expresion = str(self._obtener_expresion() or "").strip()
        if expresion and not _muestra_coincide_rango(self.respuesta, rango):
            self._programar_muestreo(limpiar_previa=False)
        elif self.respuesta and "mensaje" in self.respuesta:
            self.estado.set_text(self.respuesta["mensaje"])

    def restablecer_vista(self) -> None:
        """Recupera el encuadre base sin alterar función, semillas ni resultado previo."""
        self._rango_camara = None
        self._reencuadres += 1
        if _muestra_cubre_rango(self.respuesta, self._rango_base):
            self.estado.set_text(self.respuesta["mensaje"])
            self._actualizar_figura()
            return
        self._actualizar_figura()
        self._programar_muestreo(limpiar_previa=False)

    def ajustar_rango_base(self, rango: tuple[float, float] | None) -> None:
        """Amplía el muestreo base al calcular si la solución queda fuera de la muestra vigente."""
        if rango is None or (_muestra_cubre_rango(self.respuesta, rango) and self.respuesta is not None):
            return
        self._rango_base = rango
        if self._rango_camara is None:
            self._programar_muestreo(limpiar_previa=False)

    def dibujar_borrador(self, puntos: list[float]) -> None:
        """Actualiza los marcadores del borrador dentro del nodo Plotly."""
        self._puntos_borrador = list(puntos)
        self._actualizar_figura()

    def limpiar_borrador(self) -> None:
        """Retira los marcadores del borrador e invalida eventos de clics previos."""
        self._puntos_borrador = []
        self._revision_seleccion += 1
        self._actualizar_figura()

    def cancelar_seleccion(self) -> None:
        """Revoca cualquier selección abierta antes de cambiar el contexto del ejercicio."""
        if self._cancelar_seleccion is not None:
            self._cancelar_seleccion()

    def programar(self) -> None:
        """Revoca la muestra anterior y prepara una nueva tras la pausa de escritura."""
        self._programar_muestreo(limpiar_previa=True)

    def _programar_muestreo(self, *, limpiar_previa: bool) -> None:
        if limpiar_previa:
            self._invalidar()
        else:
            self._detener_solicitud_pendiente()
        expresion = str(self._obtener_expresion() or "").strip()
        if not expresion:
            self.estado.set_text(_MENSAJE_INICIAL)
            if not limpiar_previa:
                self._actualizar_figura()
            return
        mensaje = "Preparando la gráfica de los datos actuales…" if limpiar_previa else "Actualizando la gráfica…"
        self.estado.set_text(mensaje)
        self.tarea = programar_actualizacion(
            None, self._actualizar, self.disponible, ANTIRREBOTE_VISTA_PREVIA_SEGUNDOS)

    async def actualizar(self) -> None:
        """Calcula inmediatamente la vista previa al restaurar un ejercicio o iniciar pruebas."""
        self._invalidar()
        if self.disponible():
            self.tarea = asyncio.current_task()
            await self._actualizar()

    async def _actualizar(self) -> None:
        tarea = asyncio.current_task()
        revision = self._revision
        rango = self.rango_activo
        captura = {"expresion": self._obtener_expresion(), "x_min": rango[0], "x_max": rango[1]}
        self.estado.props("aria-busy=true")
        try:
            respuesta = await self.coordinador.ejecutar(captura)
            if respuesta is not None and self._vigente(revision, tarea, captura):
                self.respuesta = respuesta
                self._revision_muestra += 1
                self.estado.set_text(respuesta["mensaje"])
                self._actualizar_figura()
        except asyncio.CancelledError:
            return
        except Exception:
            _registro.warning("No se pudo preparar la gráfica previa de métodos abiertos")
            if self._vigente(revision, tarea, captura):
                self.respuesta = None
                self.estado.set_text("No se pudo dibujar la función. Revisa la expresión.")
                self._actualizar_figura()
        finally:
            if self.tarea is tarea:
                self.tarea = None
                if not self.estado.is_deleted:
                    self.estado.props("aria-busy=false")

    def _encuadrar(self, evento) -> None:
        _encuadrar_panel(self, evento)

    def disponible(self) -> bool:
        """Indica si los nodos siguen activos y aceptan una publicación."""
        return not self._cerrado and not self.grafica.is_deleted and not self.estado.is_deleted

    def _vigente(self, revision: int, tarea, captura: dict) -> bool:
        rango_captura = (captura["x_min"], captura["x_max"])
        return (self.disponible() and revision == self._revision and self.tarea is tarea
                and captura["expresion"] == self._obtener_expresion()
                and rango_captura == self.rango_activo)

    def _detener_solicitud_pendiente(self) -> None:
        self._revision += 1
        self.coordinador.invalidar()
        cancelar_actualizacion(self.tarea)
        self.tarea = None
        if hasattr(self, "estado") and not self.estado.is_deleted:
            self.estado.props("aria-busy=false")

    def _invalidar(self) -> None:
        self._detener_solicitud_pendiente()
        self.respuesta = None
        if hasattr(self, "grafica") and not self.grafica.is_deleted:
            self.grafica.update_figure(crear_figura_vacia())

    def cerrar(self) -> None:
        """Revoca publicaciones y trabajos pendientes al cerrar el cliente."""
        self._cerrado = True
        self.cancelar_seleccion()
        self.coordinador.cerrar()
        self._invalidar()

    def reabrir(self) -> None:
        """Acepta nuevas solicitudes y vuelve a muestrear la captura vigente."""
        self._cerrado = False
        self.coordinador.reabrir()
        self.programar()
