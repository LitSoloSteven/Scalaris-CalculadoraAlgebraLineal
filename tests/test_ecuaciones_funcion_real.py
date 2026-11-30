"""Pruebas de la representación, gramática y dominio de las ecuaciones."""
import pytest

from src.backend.excepciones import ErrorDominio
from src.backend.resolutores.raices.compartido.limites_raices import LONGITUD_MAXIMA_EXPRESION
from src.backend.resolutores.raices.compartido.validacion_raices import validar_expresion
from src.backend.resolutores.raices.continuidad.dominio.dominio_intervalo import comprobar_dominio_intervalo
from src.backend.resolutores.raices.funcion_real.evaluacion.entrada_funcion import leer_entrada_funcion
from src.backend.resolutores.raices.funcion_real.evaluacion.evaluador_funcion import compilar, evaluar_constante_real
from src.backend.resolutores.raices.metodos_abiertos import derivar_expresion


def test_representa_la_ecuacion_y_conserva_su_residuo():
    """Conserva la escritura original y permite evaluar y derivar la resta explícita."""
    entrada = leer_entrada_funcion("  ln(x)+sin(x) = 1.2  ")
    assert entrada.original == "ln(x)+sin(x) = 1.2"
    assert (entrada.izquierda, entrada.derecha) == ("ln(x)+sin(x)", "1.2")
    assert entrada.residual == "(ln(x)+sin(x))-(1.2)"
    assert compilar(entrada.original)(1.5) == compilar(entrada.residual)(1.5)
    assert derivar_expresion(entrada.original) == derivar_expresion(entrada.residual)
    with pytest.raises(ValueError):
        evaluar_constante_real("1=1")


def test_miembros_iguales_conservan_la_singularidad():
    """Los miembros se evalúan en su dominio común aunque sean iguales."""
    funcion = compilar("1/x=1/x")
    assert funcion(2) == 0
    with pytest.raises(ErrorDominio):
        funcion(0)
    with pytest.raises(ValueError, match="denominador"):
        comprobar_dominio_intervalo("1/x=1/x", (-1, 1))


@pytest.mark.parametrize(("ecuacion", "mensaje"), [
    ("x=x", "identidad"), ("1/x=1/x", "identidad"), ("x=x+1", "contradicción"),
    ("x=", "cada lado"), ("=1", "cada lado"), ("x=1=2", "una sola igualdad"),
    ("x<=1", "desigualdades"), ("x≠1", "desigualdades"), ("x==1", "comparaciones"),
    ("(x=1)", "Sintaxis inválida"),
])
def test_rechaza_ecuaciones_invalidas_o_sin_raiz_aislada(ecuacion, mensaje):
    """Expone el motivo concreto del rechazo en la validación de una resolución."""
    operacion = compilar if mensaje in {"desigualdades", "comparaciones"} else validar_expresion
    with pytest.raises(ValueError, match=mensaje):
        operacion(ecuacion)


def test_limites_del_texto_y_del_arbol_combinado():
    """Aplica el presupuesto total a miembros que por separado caben en la gramática."""
    with pytest.raises(ValueError, match="caracteres"):
        compilar("x=" + " " * LONGITUD_MAXIMA_EXPRESION + "1")
    ecuacion = "x=1.".ljust(LONGITUD_MAXIMA_EXPRESION, "0")
    with pytest.raises(ValueError, match="residual excede"):
        compilar(ecuacion)
    miembro = "+".join(["(x+x+x+x+x+x+x+x)"] * 8)
    compilar(miembro)
    with pytest.raises(ValueError, match="demasiadas operaciones"):
        compilar(f"{miembro}={miembro}")


def test_el_redondeo_no_certifica_una_contradiccion():
    """Una diferencia binaria entre decimales no prueba una contradicción real."""
    ecuacion = "x+0.1+0.2=x+0.3"
    assert validar_expresion(ecuacion) == ecuacion
