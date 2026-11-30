# Scalaris

Aplicación educativa de álgebra lineal, métodos numéricos y sistemas de numeración para la Universidad Americana (UAM). Permite resolver ejercicios, explorar gráficos interactivos y recorrer procedimientos paso a paso. Incluye Glosa, un asistente de explicación conectado a OpenRouter.

La interfaz está construida con NiceGUI, los gráficos con Plotly y el motor matemático con Python. El cálculo algebraico usa racionales exactos con `fractions.Fraction`. Los métodos de raíces calculan aproximaciones y los gráficos representan coordenadas en punto flotante.

## Herramientas

El directorio de inicio está en `/` y organiza las herramientas y escenas en cinco secciones.

### Sistemas lineales

| Herramienta | Funciones | Ruta |
| --- | --- | --- |
| Sistemas de ecuaciones | Captura matricial o por ecuaciones, incluidos sistemas homogéneos. Gauss y Gauss-Jordan identifican solución única, infinitas soluciones o un sistema incompatible. | `/algebra-lineal/sistemas` |
| Métodos iterativos | Jacobi y Gauss-Seidel para sistemas cuadrados. Comparten la captura y muestran la tabla de iteraciones, el residuo y la causa de parada. | `/algebra-lineal/metodos-iterativos` |
| Modelo de Leontief | Resolución del modelo de insumo-producto a partir de la matriz de coeficientes y la demanda. | `/algebra-lineal/leontief` |

### Matrices

| Herramienta | Funciones | Ruta |
| --- | --- | --- |
| Matrices | Evaluación de expresiones con suma, resta, producto, división por escalar, potencias, inversa, transpuesta, suma directa y producto de Kronecker. | `/algebra-lineal/matrices` |
| Matriz inversa | Gauss-Jordan sobre `[A \| I]` o adjunta mediante menores y cofactores. Incluye determinante, procedimiento, comprobación de la inversa y diagnóstico de singularidad. | `/algebra-lineal/inversa` |
| Determinantes | Eliminación con pivoteo, identificada como `lu`, y expansión de Laplace por cofactores. | `/algebra-lineal/determinantes` |
| Factorización LU | Descomposición `PA = LU` con pivoteo parcial, presentación de los factores y procedimiento. | `/algebra-lineal/factorizacion-lu` |

### Vectores y geometría

| Herramienta | Funciones | Ruta |
| --- | --- | --- |
| Vectores | Suma y resta, multiplicación por escalar, combinación lineal e independencia lineal. | `/algebra-lineal/vectores` |
| Espacios y subespacios | Análisis por generadores o restricciones lineales. Verificación de axiomas con operaciones polinómicas personalizadas sobre ℝ. | `/algebra-lineal/espacios-subespacios` |
| Transformaciones lineales | Núcleo, imagen, rango y nulidad. Aplicación de la matriz a un vector con coordenadas exactas y gráfica cuando las dimensiones lo permiten. | `/algebra-lineal/transformaciones` |

La ruta `/visualizador` reúne tres escenas:

- **Rectas y planos:** representación de sistemas de dos o tres variables.
- **Vectores:** exploración de la suma y el escalamiento de dos vectores.
- **Combinación lineal:** representación del vector objetivo y sus generadores.

Las herramientas compatibles permiten transferir datos al visualizador sin volver a introducirlos. Los gráficos son interactivos y adaptan su paleta al tema de la interfaz.

### Métodos numéricos

| Herramienta | Funciones | Ruta |
| --- | --- | --- |
| Métodos cerrados | Bisección y regla falsa. Acepta un intervalo dado o busca intervalos candidatos. Incluye gráfica, criterios de parada configurables, tabla de iteraciones y procedimiento. | `/utilidades/metodos-cerrados` |
| Métodos abiertos | Newton-Raphson con derivación simbólica y secante con dos puntos iniciales. Incluye tolerancia, límite de iteraciones, ejemplos, gráfica y procedimiento. | `/utilidades/metodos-abiertos` |

Los enlaces `/utilidades/biseccion` y `/utilidades/regla-falsa` abren Métodos cerrados con el método correspondiente preseleccionado.

Al presentar un resultado, indica el criterio de parada y su tolerancia. Un criterio de ancho compara la longitud del intervalo en unidades de `x`. Para exigir un máximo de `|f(x)|`, elige el criterio de residuo. Si un extremo ya es raíz, el cálculo puede terminar sin filas de iteración.

### Sistemas de numeración

| Herramienta | Funciones | Ruta |
| --- | --- | --- |
| Conversor de bases | Conversión de enteros entre decimal, binario, octal y hexadecimal. | `/utilidades/bases` |
| Números romanos | Suma, resta y multiplicación con presentación del procedimiento. | `/utilidades/romanos` |

## Métodos iterativos y espacios vectoriales

En **Métodos iterativos**, captura el sistema en **Matriz** o **Ecuaciones** y configura el vector inicial, la tolerancia y el máximo de iteraciones. Jacobi usa el vector de la iteración anterior. Gauss-Seidel incorpora los valores actualizados durante el mismo barrido. Puedes cambiar de método y resolver con la misma captura.

En **Espacios y subespacios**, usa **Generadores** para obtener una base y la dimensión del conjunto generado. **Restricciones** admite una matriz aumentada o ecuaciones lineales y distingue un subespacio, un conjunto afín y un conjunto vacío.

En **Operaciones personalizadas**, define el conjunto por generadores o restricciones y escribe los coeficientes racionales y los exponentes de cada coordenada de la suma y el producto por escalar. El análisis comprueba los diez axiomas mediante identidades polinómicas exactas sobre ℝ. Muestra el neutro aditivo si se certifica y distingue los axiomas que fallan de los que quedan sin verificar.

Para probarlo, selecciona **Recta y = 1 con operaciones trasladadas**, pulsa **Cargar ejemplo** y luego **Analizar**. El resultado certifica el neutro aditivo `(0, 1)`. Puedes abrir el desarrollo de cada axioma, explicarlo con Glosa o exportar el resultado y sus pruebas a PDF.

### Resolutores en Python

| Resolutor | Funciones | Módulo |
| --- | --- | --- |
| Gauss-Seidel | Resuelve sistemas cuadrados usando los valores actualizados durante cada iteración. Devuelve la traza, el residuo y la causa de parada. | [Gauss-Seidel](src/backend/resolutores/sistemas_lineales/gauss_seidel/gauss_seidel.py) |
| Jacobi | Resuelve sistemas cuadrados usando el vector de la iteración anterior. Devuelve la traza, el residuo y la causa de parada. | [Jacobi](src/backend/resolutores/sistemas_lineales/jacobi/jacobi.py) |
| Espacios y subespacios | Analiza listas de generadores y restricciones lineales. Calcula bases y dimensiones cuando corresponde y clasifica el conjunto como subespacio, conjunto afín o conjunto vacío. | [Subespacios](src/backend/resolutores/operaciones_vectores/subespacios/subespacios.py) |
| Operaciones personalizadas | Verifica los axiomas mediante residuos polinómicos exactos y devuelve el veredicto, la evidencia y los diagnósticos del análisis. | [Espacios vectoriales](src/backend/resolutores/operaciones_vectores/espacios_vectoriales/espacios_vectoriales.py) |

## Captura y resultados

- Las entradas algebraicas admiten enteros, decimales y fracciones como `-3/7`. Las celdas algebraicas rechazan notación científica. Los campos reales de los métodos de raíces admiten tolerancias como `1e-6`.
- Las cuadrículas permiten navegar con flechas y distribuir tablas pegadas en formato TSV, como las copiadas desde una hoja de cálculo.
- Las vistas ofrecen previsualización matemática, validación de entradas y procedimientos según la operación. Los reproductores permiten recorrer los pasos disponibles.
- Al cambiar los datos se invalida el resultado anterior. Las vistas que calculan en segundo plano descartan respuestas que ya no corresponden a la captura vigente.
- Los sistemas permiten alternar entre captura matricial y ecuaciones, y recuperar ejercicios desde el historial de sesión.
- Las herramientas compatibles permiten compartir datos matriciales entre vistas y exportar resultados y procedimientos a PDF.
- En suma y resta de vectores, el modo estricto rechaza orientaciones incompatibles; sin él, se puede ajustar la orientación y mostrar ese ajuste en el procedimiento.
- Los controles para añadir o eliminar vectores se muestran cuando la cantidad es variable. Se ocultan en suma/resta, escalar y la escena de dos vectores del visualizador.

### Límites principales

| Entrada | Límite |
| --- | --- |
| Dimensiones de sistemas | Hasta 10 ecuaciones y 10 variables; la vista previa de ecuaciones tiene un presupuesto adicional de 48 celdas de coeficientes. |
| Matrices del evaluador | Hasta 10 filas y 10 columnas por matriz. |
| Expresión matricial | Hasta 2048 caracteres y 32 operaciones; también se limita el volumen de la traza. |
| Inversa por Gauss-Jordan | Orden máximo de 50; las vistas previas y el contexto de explicación tienen límites menores. |
| Inversa por adjunta | Orden máximo de 8, sujeto al presupuesto de cofactores y al tamaño de los racionales. |
| Determinante por cofactores | Orden máximo de 8, con presupuesto adicional de expansión. |
| Dimensión de vectores | Hasta 10 componentes. |
| Operaciones polinómicas personalizadas | Hasta 128 términos por coordenada y grado total máximo de 8 por monomio. El cálculo aplica además un presupuesto de expansión. |
| Combinación lineal | Hasta 9 vectores en la captura: el objetivo `b` y hasta 8 generadores. |
| Independencia lineal | De 1 a 10 vectores. |
| Modelo de Leontief | De 2 a 8 sectores. |
| Transformaciones lineales | Hasta 8 filas y 8 columnas. |
| Métodos de raíces | Expresiones de hasta 512 caracteres y hasta 500 iteraciones. Precisión decimal de bisección entre 0 y 15. |
| Newton-Raphson y secante | Tolerancia entre `1e-15` y `1`; máximo de 500 iteraciones. |
| Jacobi y Gauss-Seidel | Hasta 10 incógnitas y 100 iteraciones; aplican presupuestos adicionales de operaciones y tamaño de los racionales. |

Los límites y las tolerancias se definen en [las constantes del dominio](src/backend/constantes.py). Cada herramienta aplica además las restricciones de su operación y de su captura.

## Glosa

Glosa es el asistente de explicación de Scalaris. Puede recibir el contexto del ejercicio y de sus pasos para responder preguntas y ofrecer sugerencias. La comunicación con los modelos se realiza desde Python mediante OpenRouter.

Su configuración es opcional: las herramientas matemáticas no necesitan una clave de IA para calcular. Sin `OPENROUTER_API_KEY`, Glosa informa que el servicio no está configurado. Los modelos disponibles y sus condiciones dependen del proveedor; se pueden seleccionar mediante variables de entorno.

Las consultas enviadas a Glosa pueden incluir datos del ejercicio y mensajes del usuario. Evita introducir información sensible. Sus explicaciones son un apoyo de estudio y conviene contrastarlas con el resultado del motor y el procedimiento mostrado.

## Interfaz

Scalaris dispone de tres temas: **Papel**, **Marea** y **Medianoche**. Comparte tokens de espaciado, tipografía, color y movimiento entre las herramientas.

La interfaz incluye una presentación inicial con ejemplos interactivos, un directorio de herramientas, navegación contextual y un panel lateral de Glosa. Las vistas de cálculo incluyen un control para silenciar los sonidos de interacción. Los selectores de operaciones adaptan su distribución al espacio disponible.

Los componentes incorporan estados de foco, manejo de teclado y reglas para movimiento reducido. La compatibilidad visual en un dispositivo o nivel de zoom concreto debe comprobarse en el navegador; la suite automatizada no sustituye esa revisión.

## Instalación y ejecución local

### Requisitos

- Python con soporte para las dependencias indicadas a continuación.
- Un navegador moderno.
- Node.js para ejecutar la suite completa, que incluye pruebas de JavaScript. No se necesita para iniciar el servidor Python.
- Acceso a Internet para instalar dependencias y usar Glosa. La configuración actual también carga MathJax y la tipografía desde servicios externos.

El entorno de referencia comprobado usa **Python 3.14.7**, **NiceGUI 3.16.0**, **Plotly 7.0.0** y **Node.js 24.20.0**. Esto identifica el entorno utilizado; no establece una versión mínima compatible.

### Preparar el entorno

```bash
git clone https://github.com/LitSoloSteven/Scalaris-CalculadoraAlgebraLineal.git
cd Scalaris-CalculadoraAlgebraLineal
python -m venv venv
```

En Windows PowerShell, activa el entorno con:

```powershell
.\venv\Scripts\Activate.ps1
```

En Linux o macOS:

```bash
source venv/bin/activate
```

Instala las dependencias del entorno de referencia, incluidas las necesarias para ejecutar las pruebas:

```bash
python -m pip install -r requirements.txt
```

El archivo fija las versiones directas del entorno de referencia. Las dependencias transitivas se resuelven durante la instalación.

### Configurar el entorno

Copia `.env.example` a `.env` en la raíz, si este último aún no existe.

En PowerShell:

```powershell
Copy-Item .env.example .env
```

En Linux o macOS:

```bash
cp .env.example .env
```

Edita la copia local y configura `STORAGE_SECRET` con una cadena larga y aleatoria. Puedes generar una con:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

No publiques la clave de almacenamiento ni las credenciales de OpenRouter. Los archivos `.env` reales están excluidos del control de versiones.

| Variable | Uso |
| --- | --- |
| `STORAGE_SECRET` | Secreto de almacenamiento de NiceGUI. Obligatorio cuando `SCALARIS_ENV=production`. |
| `SCALARIS_ENV` | Con el valor `production`, exige el secreto y habilita una caché de recursos estáticos de una hora. Fuera de producción, esa caché se configura a cero. |
| `OPENROUTER_API_KEY` | Credencial opcional para Glosa. |
| `OPENROUTER_PRIMARY_MODEL` | Identificador del modelo principal. Si la variable no existe, se usa el valor definido en `src/ai/constantes.py`; un valor vacío no activa ese respaldo. |
| `OPENROUTER_FALLBACK_MODELS` | Modelos de reserva separados por comas. |
| `SCALARIS_NAV` | Activa la navegación actualizada; habilitada por defecto. |
| `SCALARIS_DOCK` | Activa el panel lateral de Glosa; habilitado por defecto. |
| `SCALARIS_PROACTIVE` | Activa las sugerencias proactivas; habilitadas por defecto. |

Las tres banderas aceptan `1/0`, `true/false`, `on/off` y `yes/no`, sin distinguir mayúsculas. El arranque carga `.env` de la raíz y también admite `src/ai/.env`; las variables ya presentes en el entorno tienen prioridad.

La plantilla deja `OPENROUTER_PRIMARY_MODEL=` vacío. Para habilitar Glosa, configura la clave y un identificador de modelo válido, o elimina esa línea si quieres utilizar el modelo predeterminado. Dejarla vacía no equivale a omitirla.

### Iniciar Scalaris

Desde la raíz del repositorio y con el entorno activado:

```bash
python -m src.main
```

También se admite `python src/main.py`. Abre la dirección que indique NiceGUI en la terminal, normalmente `http://localhost:8080`, y detén el servidor con `Ctrl+C`.

El punto de entrada carga la configuración y delega en [la aplicación frontend](src/frontend/aplicacion.py), que registra las rutas y los recursos estáticos. La carpeta de recursos se sirve bajo `/assets`.

## Estructura del proyecto

```text
src/
  main.py                  Punto de entrada
  backend/
    modelos/               Representaciones matemáticas
    resolutores/           Sistemas lineales, matrices, vectores, raíces y sistemas de numeración
    geometria/             Cálculo y datos para escenas geométricas
    utilidades/            Validación, formato y funciones compartidas
    constantes.py          Límites y tolerancias del dominio
  frontend/
    aplicacion.py          Arranque de NiceGUI
    rutas.py               Registro de páginas
    navegacion/            Catálogo, consultas y redirecciones
    vistas/                Composición de las herramientas
    controladores/         Adaptación entre interfaz y dominio
    componentes/           Captura, selectores, resultados y Glosa
    recursos/              CSS, JavaScript, plantillas e imágenes
  ai/                      Cliente de OpenRouter, contexto y respuestas
tests/                     Pruebas Python y JavaScript
pytest.ini                 Configuración de descubrimiento de pruebas
requirements.txt           Dependencias directas del entorno de referencia
.env.example               Plantilla de configuración sin credenciales
```

El dominio matemático no depende de NiceGUI. Los controladores adaptan las entradas y las respuestas; las vistas montan la interfaz con componentes compartidos. El catálogo vigente de herramientas y rutas está en [navegación](src/frontend/navegacion/catalogo.py).

## Verificación

Con el entorno activado, ejecuta la suite completa desde la raíz:

```bash
python -m pytest -q
```

La configuración descubre `tests/test_*.py`. Una prueba de integración ejecuta también los archivos `tests/test_*.js` con el ejecutor nativo de Node.js. Algunas comprobaciones de JavaScript usan `--expose-internals`, por lo que se recomienda el entorno de referencia indicado. No hace falta instalar paquetes de npm. Node.js debe estar disponible en el `PATH` de la terminal que ejecuta pytest.

Para ejecutar un archivo de prueba concreto, indica su ruta a `python -m pytest`. Las comprobaciones cubren algoritmos, aritmética exacta, contratos de controladores, captura, ciclo de vida de las vistas y comportamiento de scripts de cliente. Algunas pruebas construyen componentes NiceGUI con el transporte simulado; no equivalen a una prueba visual en un navegador.

Para comprobar además la compilación de los módulos Python:

```bash
python -m compileall -q src tests
```

La revisión visual debe incluir los tres temas, una ventana de 320 píxeles de ancho, zoom al 200 %, navegación con teclado y movimiento reducido. Comprueba el directorio de inicio, los selectores de métodos y las escenas del visualizador. Revisa que las fórmulas y tablas se puedan desplazar sin ocultar controles.

Las verificaciones con Playwright pueden generar capturas, instantáneas de página y registros en `.playwright-mcp/`. Esta carpeta contiene evidencia local temporal, está excluida mediante `.gitignore` y no debe publicarse en el repositorio.

## Guiones de demostración

- [Operaciones matriciales, Leontief y transformaciones](docs/DEMOSTRACION_P5.md)
- [Bisección](docs/DEMOSTRACION_BISECCION.md)
- [Regla falsa](docs/DEMOSTRACION_REGLA_FALSA.md)
- [Inversa por adjunta](docs/DEMOSTRACION_INVERSA_ADJUNTA.md)
- [Espacios y subespacios](docs/DEMOSTRACION_SUBESPACIOS.md)

## Participantes

- Steven Cuadra
- Carlos Rodriguez
- Roger Marcel Sequeíra Espinoza


## Cómo usar Scalaris

1. Ejecuta la aplicación y abre el directorio de inicio. Elige la herramienta según el tipo de ejercicio.
2. Introduce los datos o carga un ejemplo. En las matrices escribe cada fracción en una celda, como `2/3`. Puedes pegar tablas con tabuladores y saltos de línea.
3. Revisa la vista previa y selecciona el método disponible. En raíces, configura el intervalo o los puntos iniciales, el criterio de parada y el límite de iteraciones.
4. Resuelve y recorre el procedimiento. Comprueba la clasificación, las condiciones del método y la causa de parada antes de interpretar la respuesta.
5. Usa las transferencias entre herramientas compatibles para continuar el análisis. Exporta desde el control PDF de cada vista que lo ofrezca. El historial conserva capturas según la herramienta y la sesión.

### Ejemplos de captura

| Objetivo | Datos de ejemplo | Herramienta |
| --- | --- | --- |
| Resolver un sistema | Matriz `[[2, 1], [1, -1]]`, términos `[5, 1]` | Sistemas de ecuaciones |
| Evaluar una expresión | Define matrices compatibles y escribe `2A-B` o `A*B` | Matrices |
| Obtener una inversa | Matriz `[[1, 2], [3, 4]]`, método Gauss-Jordan o Adjunta | Matriz inversa |
| Aproximar una raíz | `x^3-4*x-9`, intervalo `[2, 3]`, criterio de ancho `1e-6` | Métodos cerrados |
| Aplicar Newton | `x^2-2`, punto inicial `1.5`, tolerancia `1e-6` | Métodos abiertos |
| Aplicar secante | `x^2-2`, puntos iniciales `1` y `2`, tolerancia `1e-6` | Métodos abiertos |

## Interpretación matemática

### Aritmética y procedimientos

Los sistemas y operaciones algebraicas trabajan con enteros y fracciones exactas capturados como texto. Las raíces de funciones son aproximaciones numéricas. Las conversiones para dibujar una escena geométrica no cambian la respuesta racional mostrada en las herramientas algebraicas.

Gauss y Gauss-Jordan admiten sistemas rectangulares. Un sistema puede tener solución única, una familia paramétrica o ninguna solución. Una matriz singular permite calcular el determinante y justificar que no tiene inversa. Los métodos iterativos pueden detenerse por límites o falta de convergencia y deben interpretarse según su diagnóstico.

### Expresiones para raíces

La entrada actual recibe una expresión `f(x)` cuya raíz se busca. Admite `x`, constantes y funciones permitidas por la gramática, como `sin(x)`, `cos(x)`, `tan(x)`, `exp(x)`, `ln(x)` y `sqrt(x)`. Las potencias pueden escribirse con `^` y la captura normaliza notación matemática habitual. Revisa siempre la previsualización y la unidad angular; para los ejercicios trigonométricos del banco final se usa radianes.

Para resolver `ln(x)+sin(x)=1.2`, escribe actualmente `ln(x)+sin(x)-1.2`. La aceptación directa de ecuaciones con ambos miembros está pendiente. Si el enunciado solamente contiene una expresión sin igualdad, confirma el problema antes de asumir un valor para el miembro faltante.

Los denominadores deben ser distintos de cero, los argumentos de logaritmos positivos y los radicales reales deben respetar su dominio. Un cambio de signo a través de una discontinuidad no demuestra la existencia de una raíz. La búsqueda de intervalos candidatos ayuda a explorar y no certifica que se hayan encontrado todas las raíces.

### Tolerancia y cifras mostradas

En Bisección se pueden seleccionar criterios diferentes. El ancho del intervalo, el residuo `|f(x)|` y el error relativo aproximado son magnitudes distintas. Cumplir una tolerancia de ancho de `1e-6` no implica que el residuo sea menor que `1e-6`. Regla falsa y los métodos abiertos informan la condición que efectivamente determinó la parada.

Los decimales de presentación no sustituyen la tolerancia del algoritmo. Los valores internos conservan su precisión y las tablas permiten inspeccionar el cálculo. Una raíz detectada en un extremo puede terminar sin iteraciones. La convergencia por residuo no certifica por sí sola unicidad ni una cota general del error en x.

## Datos, conexión y configuración

Scalaris es una aplicación web de ejecución local. El historial y los estados de cliente utilizan el almacenamiento de NiceGUI; los archivos de sesión locales viven en `.nicegui/`, están excluidos de Git y pueden contener ejercicios introducidos. Su persistencia depende de la sesión, la herramienta y el entorno. La exportación PDF permite conservar los resultados fuera de esa sesión.

El cálculo matemático se ejecuta en Python. Glosa envía al proveedor OpenRouter el mensaje y el contexto preparado para la explicación. Su disponibilidad depende de la credencial, el modelo, la conexión y los límites del proveedor. Las explicaciones de Glosa deben contrastarse con el procedimiento calculado.

La interfaz utiliza recursos externos como MathJax y tipografías. Para una demostración sin conexión, verifica previamente la carga y la caché de esos recursos. El modo `production` exige `STORAGE_SECRET`; publicar un servicio en Internet requiere además preparar el alojamiento y sus controles de acceso según el entorno de despliegue.

## Resolución de problemas

| Situación | Comprobación |
| --- | --- |
| Falta una dependencia al iniciar | Activa el entorno virtual y ejecuta `python -m pip install -r requirements.txt`. |
| La suite falla al ejecutar JavaScript | Comprueba `node --version` y que Node.js esté disponible en el `PATH` de esa terminal. |
| Glosa informa que no está configurada | Revisa la clave y un modelo válido. La variable del modelo vacía requiere configuración explícita. |
| La función se rechaza por contener `=` | Escribe la diferencia entre el miembro izquierdo y el derecho. |
| El método informa falta de cambio de signo | Revisa el dominio y el intervalo. En métodos abiertos revisa los puntos iniciales y su diagnóstico. |
| Se alcanza un límite numérico o de expansión | Reduce el tamaño o la precisión solicitada según el mensaje. Para inversas grandes selecciona Gauss-Jordan. |
| La exportación PDF o una fórmula se ve incompleta | Espera el renderizado, comprueba la conexión para los recursos y repite la exportación con el resultado vigente. |

## Contribuciones y publicación

El equipo trabaja con ramas de funcionalidad o corrección y utiliza `develop` para integración y `main` para las entregas. Antes de integrar, ejecuta las pruebas y comprueba el procedimiento de los ejemplos afectados. Las convenciones y responsabilidades están en [el manual de GitFlow](docs/Manual_GitFlow_.md).

Para publicar `develop` en `main`, conserva la ascendencia entre las ramas mediante merge commit. Si se integra una rama que concilia el historial, conserva también sus dos padres mediante merge commit o avance rápido. Un squash de esa conciliación elimina la relación que permite las fusiones posteriores. El estado del repositorio remoto debe verificarse al publicar.

## Licencia

El código propio de Scalaris se distribuye bajo la [licencia MIT](LICENSE). Las dependencias, las bibliotecas incorporadas y los recursos de terceros conservan sus respectivas licencias y avisos de autoría.
