# Demostración de espacios y subespacios vectoriales

## Arranque y revisiones

El 28 de noviembre de 2026 se reprodujo el recorrido en la candidata `08b00468` de `feature/semana-16-inversa-adjunta-ui` y en una copia del código de `develop` en `99a96a75`, confirmado por GitHub. Se usó Python 3.14.7, NiceGUI 3.16.0 y Chromium 156.0.8078.4 a 1440 × 900 en el tema Papel. [Revisión de `develop`](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/commit/99a96a752e9d57531c91e41f19b26668afd6de61)

El arranque habitual desde la raíz es `python -m src.main`. En la dirección que anuncie NiceGUI, normalmente `http://localhost:8080`, abre **Vectores y geometría → Espacios y subespacios**. Para comprobar ambas revisiones, se inició la misma aplicación con un puerto local distinto en cada copia (`18950` para la candidata y `18951` para `develop`). [Arranque documentado en el README](../README.md)

```powershell
@'
from nicegui import ui
from src.frontend.aplicacion import inicializar_aplicacion, resolver_secreto_almacenamiento

inicializar_aplicacion()
ui.run(host="127.0.0.1", port=18950, show=False, reload=False,
       title="Scalaris", language="es", storage_secret=resolver_secreto_almacenamiento({}))
'@ | .\venv\Scripts\python.exe -
```

La URL de la candidata fue `http://127.0.0.1:18950/algebra-lineal/espacios-subespacios`. Detén el servidor con `Ctrl+C` al terminar.

## Generadores

1. Abre **Generadores** con la dimensión inicial 3. Pulsa **Añadir Vector** dos veces. En cada columna, de arriba abajo, escribe `v₁ = (1, 2, 3)`, `v₂ = (2, 4, 6)` y `v₃ = (0, 1, 1)`. Pulsa **Analizar**.
2. El resumen mostró rango y dimensión 2. La base contiene `v₁` y `v₃`. La relación `v₂ = 2v₁` explica por qué se omite la segunda columna. Abre **Índice de pasos por fases** para consultar la traza. Desde **Matriz de generadores V**, pulsa **Paso siguiente**. Los pasos 3 y 6 muestran pivotes en las columnas 1 y 3. El paso 11 lee la base de las columnas originales.
3. Recarga la página. La captura inicial pide escribir los generadores. Añade un segundo vector, escribe `0` en las seis celdas y pulsa **Analizar**. El resultado identifica `W = {0}`, con base vacía `∅`, rango 0 y dimensión 0.

## Restricciones

1. Selecciona **Restricciones** con dimensión ambiente 3. Abre la pestaña **Ecuaciones**, pulsa **Quitar ecuación** hasta dejar una fila y escribe `x1+x2+x3=0` en **Ecuación 1**. Pulsa **Analizar**. El resultado mostró un núcleo homogéneo de dimensión 2. La base es `{(-1, 1, 0), (-1, 0, 1)}` y cada vector satisface la ecuación.
2. Cambia a **Matriz**. Comprueba que la fila aumentada es `[1, 1, 1 | 0]` y vuelve a pulsar **Analizar**. Se reprodujeron la clasificación, el rango y la base exacta.
3. Recarga la página, vuelve a **Restricciones** y pulsa **Reducir dimensión ambiente** una vez para trabajar en ℝ². Abre **Ecuaciones**, deja una fila y escribe `x1+x2=1`. Pulsa **Analizar**. El resultado mostró un conjunto afín de dimensión afín 1, con punto particular `(1, 0)` y dirección `(-1, 1)`. El **Testigo del origen** explica que al sustituir `(0, 0)` se obtiene `0 = 1`, por lo que el conjunto carece del origen y no es subespacio.
4. Cambia a **Matriz** y verifica la fila `[1, 1 | 1]`. Al pulsar **Analizar** se reprodujeron el veredicto afín, el testigo y la parametrización.

**VERIFICADO.** Los cuatro resultados y la equivalencia de ambos formatos de restricciones se observaron en las dos revisiones. En el código, las dos modalidades pasan por `ReductorFilas.reducir()` con `CONFIGURACION_EXACTA`. [Motor de subespacios](../src/backend/resolutores/operaciones_vectores/subespacios/subespacios.py#L140)

Durante una recarga de la copia de `develop`, Windows registró un reinicio de conexión (`WinError 10054`). El recorrido terminó con los resultados esperados.

**NO PROBADO visualmente.** El navegador aislado no resolvió los dominios de MathJax y la fuente externa. Se comprobaron los textos, los vectores y la traza del DOM, con las fórmulas en su representación LaTeX. Para verificar su composición visual, abre la página con acceso a esos recursos, repite el caso homogéneo y comprueba la fórmula en **Familia paramétrica del núcleo**. Repite en Papel, Marea y Medianoche, a 320 px y al 200 % de zoom. Usa Tab para comprobar el foco y las flechas para mover la fórmula dentro de su región.

## Pruebas

```powershell
.\venv\Scripts\python.exe -m pytest -q tests/test_subespacios_generadores_frontend.py tests/test_subespacios_restricciones_frontend.py tests/test_subespacios_cambio_modo.py tests/test_subespacios_filas_restricciones.py tests/test_integracion_subespacios.py
.\venv\Scripts\python.exe -m pytest -q -o console_output_style=count
.\venv\Scripts\python.exe -m compileall -q src tests
git diff --check
```

En `1d0788ab` pasaron las 43 pruebas dirigidas y las 7.073 de la suite completa. Pasaron también la compilación y `git diff --check`. La suite emitió un aviso de obsolescencia de `httpx` con `starlette.testclient`.

La prueba de integración nueva monta la ruta, la captura y el motor reales con el transporte de prueba del repositorio. Cubre las cuatro entradas y compara las salidas completas de ambos formatos de restricciones. [Pruebas de integración](../tests/test_integracion_subespacios.py)

## Evidencia para el cierre en GitHub

| Issue | Evidencia verificada | Pendiente |
| --- | --- | --- |
| [#112 · Integración y ejemplos](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/issues/112) | Ambos modos llegan al motor y muestran sus resultados. Los cuatro ejemplos se reprodujeron en la candidata y en el `develop` remoto consultado. | Incorporar esta guía y la prueba de integración a `develop`, confirmar ambas rutas en la revisión integrada y cerrar el issue. |
| [#102 · Espacios y subespacios](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/issues/102) | Base original, dimensión y reducción para generadores. Clasificación, justificación y base del núcleo para restricciones. Reutilización del reductor exacto y pruebas para los casos requeridos. | Después del cierre de #112, volver a confirmar los criterios y el estado de sus subissues antes de cerrar #102. |

En la consulta a GitHub, los issues #110 y #111 figuraban cerrados. #112 y #102 seguían abiertos. En `99a96a75` ya estaba la herramienta, con la guía y la prueba nueva aún pendientes de integración. [#110 · Motor](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/issues/110) · [#111 · Interfaz](https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal/issues/111)
