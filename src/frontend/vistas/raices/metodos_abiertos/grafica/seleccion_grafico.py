"""Borrador accesible para elegir semillas de Newton-Raphson y Secante en el gráfico."""
from src.frontend.componentes.raices.captura.borrador_intervalo_raices import (
    construir_borrador,
    enfocar_boton_borrador,
    siguiente_extremo,
)
from src.frontend.controladores.raices.compartido.ejecucion.seleccion_muestra_raices import (
    abscisa_muestreada,
    puntos_borrador,
)
from .encuadre import validar_semillas_borrador

_ETIQUETAS = ("Punto inicial x0 del borrador", "Segundo punto x1 del borrador")
_INSTRUCCION_NEWTON = "Selecciona un punto de la curva, no el fondo del gráfico, o escribe x0."
_INSTRUCCION_SECANTE = "Selecciona dos puntos de la curva, no el fondo del gráfico, o escribe x0 y x1."
_ESTADO_NEWTON = "Escribe x0 o selecciona un punto de la curva."
_ESTADO_SECANTE = "Escribe x0 y x1 distintos o selecciona dos puntos de la curva."
_CONFIRMAR_NEWTON = "Confirmar punto inicial"
_CONFIRMAR_SECANTE = "Confirmar puntos iniciales"


class SeleccionGraficoAbiertos:
    """Prepara semillas desde la curva o campos de texto sin iniciar el cálculo."""

    def __init__(self, vista):
        self.vista = vista
        self.activa = False
        self._metodo_borrador = "newton"

    def construir(self) -> None:
        """Monta botón de inicio, campos del borrador, confirmación, cancelación y Escape."""
        construir_borrador(
            self,
            _INSTRUCCION_NEWTON,
            self._dibujar_borrador,
            etiquetas=_ETIQUETAS,
            texto_confirmar=_CONFIRMAR_NEWTON,
        )
        self.vista.previa.grafica.on("plotly_click", self._marcar)

    def iniciar(self) -> None:
        """Abre un borrador vacío adaptado al método activo sin tocar la captura."""
        if not self.vista.previa.disponible():
            return
        es_secante = self.vista.metodo.value == "secante"
        self._metodo_borrador = "secante" if es_secante else "newton"
        self.activa = True
        for campo in self.campos:
            campo.set_value("")
        self.campos[1].set_visibility(es_secante)
        self.instruccion.set_text(_INSTRUCCION_SECANTE if es_secante else _INSTRUCCION_NEWTON)
        self.boton_confirmar.set_text(_CONFIRMAR_SECANTE if es_secante else _CONFIRMAR_NEWTON)
        self.estado.set_text(_ESTADO_SECANTE if es_secante else _ESTADO_NEWTON)
        self.region.set_visibility(True)
        self.campos[0].run_method("focus")

    def _marcar(self, evento) -> None:
        panel = self.vista.previa
        if not self.activa or not panel.disponible() or not panel.respuesta or panel.respuesta.get("estado") != "EXITO":
            return
        abscisa = abscisa_muestreada(getattr(evento, "args", None), panel.respuesta["muestra"], panel.identidad)
        if abscisa is None:
            return
        if self._metodo_borrador == "newton":
            self.campos[0].set_value(str(abscisa))
            self.estado.set_text("Punto inicial seleccionado. Confirma para copiarlo a la captura.")
            return
        campo = siguiente_extremo(self.campos)
        campo.set_value(str(abscisa))
        self._actualizar_estado_secante()

    def _actualizar_estado_secante(self) -> None:
        if not self.campos[1].value:
            self.estado.set_text("Primer punto x0 seleccionado. Elige el segundo punto x1.")
            return
        try:
            validar_semillas_borrador("secante", self.campos[0].value, self.campos[1].value)
        except ValueError as error:
            self.estado.set_text(str(error))
            return
        self.estado.set_text("Puntos x0 y x1 seleccionados. Confirma para copiarlos a la captura.")

    def _dibujar_borrador(self) -> None:
        if not self.activa:
            return
        valores = (
            (self.campos[0].value, self.campos[1].value)
            if self._metodo_borrador == "secante"
            else (self.campos[0].value,)
        )
        self.vista.previa.dibujar_borrador(puntos_borrador(valores))

    def confirmar(self) -> None:
        """Valida las semillas y las copia a la captura en su orden sin ejecutar cálculo."""
        if not self.activa or not self.vista.previa.disponible():
            return
        try:
            semillas = validar_semillas_borrador(self._metodo_borrador, self.campos[0].value, self.campos[1].value)
        except ValueError as error:
            self.estado.set_text(str(error))
            return
        self.cancelar()
        self.vista.aplicar_semillas(semillas)

    def cancelar(self, *, devolver_foco: bool = False) -> None:
        """Descarta los marcadores y devuelve el foco cuando la cancelación es explícita."""
        if self.activa:
            self.activa = False
            self.vista.previa.limpiar_borrador()
        if hasattr(self, "region") and not self.region.is_deleted:
            self.region.set_visibility(False)
        if devolver_foco:
            enfocar_boton_borrador(getattr(self, "inicio", None))
