"""Composición de la captura, la gráfica previa y la solución de raíces."""
from nicegui import ui

from src.frontend.componentes.aplicacion.controles.estructura_aplicacion import crear_estructura_aplicacion
from src.frontend.componentes.aplicacion.controles.selector_opciones import SelectorOpciones
from src.frontend.componentes.glosa.panel.panel_ia import PanelIA
from src.frontend.componentes.raices.captura.campo_funcion_real import crear_campo_funcion
from src.frontend.componentes.raices.captura.estructura_metodos_raices import montar_estructura_metodos_raices
from src.frontend.componentes.raices.captura.previa_expresion_raices import crear_previa_matematica
from src.frontend.controladores.compartido.sesion.sesion_matricial import actualizar_contexto
from src.frontend.controladores.raices.metodos_abiertos import resolver_captura
from src.frontend.navegacion import ruta_de
from src.frontend.vistas.raices.metodos_abiertos.grafica.figura import rango_ventana_resultado
from src.frontend.vistas.raices.metodos_abiertos.grafica.seleccion_grafico import SeleccionGraficoAbiertos
from src.frontend.vistas.raices.metodos_abiertos.grafica.vista_previa import PanelVistaPrevia
from src.frontend.vistas.raices.metodos_abiertos.piezas_captura import (
    actualizar_figura_vista,
    construir_acciones,
    construir_campos,
    limpiar_captura_vista,
    restaurar_captura_vista,
    vincular_ciclo_vida,
)
from src.frontend.vistas.raices.metodos_abiertos.salida.contexto import construir_contexto, construir_senales
from src.frontend.vistas.raices.metodos_abiertos.salida.salida import SalidaMetodosAbiertos

_TOLERANCIA_POR_DEFECTO = "1e-6"
_LIMITE_POR_DEFECTO = "100"


class VistaMetodosAbiertos:
    """Orquesta la captura, la gráfica dinámica, Glosa y la presentación de la solución."""

    def __init__(self):
        self.salida = SalidaMetodosAbiertos(self._actualizar_figura, self)
        self.previa = self.previa_formula = self.grafica = self.seleccion_grafico = None
        self.resultados = self.contenedor_reproductor = self.panel_ia = None
        self._restaurando = self._cerrada = False

    @property
    def ultimo_resultado(self):
        """Devuelve el último resultado calculado para los consumidores de la vista."""
        return self.salida.resultado

    @property
    def fila_activa(self):
        """Devuelve la iteración que está seleccionada en la gráfica."""
        return self.salida.fila_activa

    @property
    def reproductor(self):
        """Expone el reproductor de pasos que presenta el procedimiento actual."""
        return self.salida.reproductor

    @property
    def tabla_iteraciones(self):
        """Devuelve la tabla de iteraciones creada para el resultado actual."""
        return self.salida.tabla.tabla

    def construir(self) -> None:
        """Monta la página, Glosa y conecta sus controles de entrada."""
        self.panel_ia = PanelIA(self)
        crear_estructura_aplicacion(
            self, ruta_activa=ruta_de("metodos_abiertos"), al_alternar_ia=self.panel_ia.alternar,
        )
        regiones = montar_estructura_metodos_raices(
            "Métodos abiertos",
            "Resuelve f(x) = 0 con Newton-Raphson o el método de la secante.",
            self._construir_captura,
            self._construir_grafica,
        )
        self.resultados, self.contenedor_reproductor = regiones.resultados, regiones.procedimiento
        self._conectar_eventos()
        vincular_ciclo_vida(self)
        self.panel_ia.construir()
        self.previa.programar()

    def _construir_captura(self) -> None:
        self.metodo = SelectorOpciones(
            (("newton", "Newton-Raphson", "Newton-Raphson"),
             ("secante", "Secante", "Secante")),
            "newton", self._cambio_metodo, "Método de resolución",
        ).classes("metodos-abiertos-metodo")
        self.expresion = crear_campo_funcion(valor="", ejemplo=None)
        self.previa_formula = crear_previa_matematica()
        construir_campos(self)
        construir_acciones(self)

    def _construir_grafica(self) -> None:
        self.previa = PanelVistaPrevia(
            lambda: self.expresion.value,
            self._actualizar_figura_previa,
            lambda: (self.metodo.value, self.x0.value, self.x1.value),
        )
        self.previa.construir()
        self.grafica = self.previa.grafica
        self.seleccion_grafico = SeleccionGraficoAbiertos(self)
        self.seleccion_grafico.construir()
        self.previa.vincular_seleccion(self.seleccion_grafico.cancelar)

    def _conectar_eventos(self) -> None:
        self.x1.set_visibility(False)
        self.expresion.on_value_change(self._editar_expresion)
        for campo in (self.x0, self.x1, self.tolerancia, self.limite):
            campo.on("keydown.enter", self.calcular)
            campo.on_value_change(self._editar_campo)

    def _cambio_metodo(self, _evento) -> None:
        self.x1.set_visibility(self.metodo.value == "secante")
        if self.previa is not None:
            self.previa.cancelar_seleccion()
        if self._restaurando:
            return
        if self.previa_formula is not None:
            self.previa_formula.refrescar(self.expresion.value or "")
        self.invalidar_resultado()

    def _editar_campo(self, _=None) -> None:
        if not self._restaurando:
            self.invalidar_resultado()

    def invalidar_resultado(self, _=None) -> None:
        """Retira el resultado anterior cuando cambia cualquier dato de entrada."""
        self.salida.limpiar(self.resultados, self.contenedor_reproductor)
        if self.previa is not None:
            self.previa.establecer_titulo("Gráfica previa")
        self._actualizar_figura(None)

    def _editar_expresion(self, _) -> None:
        if self._restaurando:
            return
        if self.previa is not None:
            self.previa.cancelar_seleccion()
        self.invalidar_resultado()
        if self.previa_formula is not None:
            self.previa_formula.programar(self.expresion.value or "")
        if self.previa is not None:
            self.previa.reiniciar_encuadre()
            self.previa.programar()

    def aplicar_semillas(self, valores: tuple[float, ...]) -> None:
        """Copia las semillas confirmadas desde el borrador sin iniciar el cálculo."""
        self._restaurando = True
        try:
            self.x0.set_value(str(valores[0]))
            if len(valores) > 1:
                self.x1.set_value(str(valores[1]))
            self.invalidar_resultado()
        finally:
            self._restaurando = False
        if not self.x0.is_deleted:
            self.x0.run_method("focus")

    def calcular(self) -> None:
        """Resuelve la captura vigente y presenta los valores calculados."""
        if self.previa is not None:
            self.previa.cancelar_seleccion()
        self.invalidar_resultado()
        datos = resolver_captura(self._captura_actual())
        self.salida.mostrar(datos, self.resultados, self.contenedor_reproductor)
        if self.previa is not None:
            self.previa.establecer_titulo("Gráfica del resultado")
            self.previa.ajustar_rango_base(rango_ventana_resultado(datos, self.salida.fila_activa))
        self._actualizar_figura(self.salida.fila_activa)
        actualizar_contexto(self)

    def _captura_actual(self) -> dict[str, str]:
        return {
            "metodo": self.metodo.value, "expresion": self.expresion.value,
            "x0": self.x0.value, "x1": self.x1.value,
            "tolerancia": self.tolerancia.value, "limite_iteraciones": self.limite.value,
        }

    def _actualizar_figura(self, fila: dict | None) -> None:
        actualizar_figura_vista(self, fila)

    def _actualizar_figura_previa(self) -> None:
        self._actualizar_figura(self.fila_activa)

    def restaurar_captura(self, captura: dict) -> None:
        """Restaura un ejercicio en los campos sin ejecutar el cálculo."""
        restaurar_captura_vista(self, captura)

    def esta_completamente_vacio(self) -> bool:
        """Indica si la función o los puntos iniciales deben conservarse al limpiar."""
        return not any(str(campo.value or "").strip() for campo in (self.expresion, self.x0, self.x1))

    def limpiar_todo(self) -> None:
        """Restablece la captura, el resultado y las marcas de la gráfica."""
        limpiar_captura_vista(self, _TOLERANCIA_POR_DEFECTO, _LIMITE_POR_DEFECTO)

    def limpiar(self) -> None:
        """Conserva el nombre esperado por el control compartido de limpieza."""
        self.limpiar_todo()

    def obtener_contexto_ia(self):
        """Entrega a Glosa el contexto de la captura, resultado y paso vigentes."""
        return construir_contexto(self)

    def obtener_senales_ia(self):
        """Emite señales de método, estado y diagnósticos para sugerencias de Glosa."""
        return construir_senales(self)
