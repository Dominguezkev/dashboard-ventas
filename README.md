# Tablero de ventas

Tablero web que convierte un Excel de ventas en indicadores y gráficos para revisar
en el navegador. Se sube el archivo, se ven los resultados y se pueden filtrar y
descargar las ventas. Si no se sube nada, usa datos de ejemplo inventados.

Hecho con **Python**, **pandas** (lectura y resumen de tablas), **Streamlit**
(la página web) y **openpyxl** (leer archivos `.xlsx`).

**Demo online:** https://dominguezkev-dashboard-ventas-app-idimyt.streamlit.app/

La demo pública usa datos de ejemplo inventados y puede tardar unos segundos en
cargar si estuvo inactiva.

## Qué muestra

- **Total vendido**, **cantidad de ventas** y **ticket promedio** (total vendido
  dividido por la cantidad de ventas; si no hay ventas se muestra `—`).
- **Ventas por producto** (gráfico de barras) y **ventas por mes** (gráfico de líneas).
- **Filtros** por rango de fechas y por uno o más productos. Los indicadores, los
  gráficos y la descarga usan lo que quede filtrado.
- **Descarga** de las ventas filtradas en un Excel (`ventas_filtradas.xlsx`).
- **Avisos claros** si el archivo no se puede leer, si faltan columnas o si no
  quedan filas válidas. Las filas con problemas se descartan y se informa cuántas
  fueron.

## Capturas

![Tablero con datos de ejemplo](capturas/tablero.png)

![Tablero filtrado por producto](capturas/filtros.png)

![Aviso cuando faltan columnas](capturas/error-columnas.png)

Las capturas usan los datos de ejemplo inventados del repositorio.

## Probar en tu máquina

Requiere Python 3.11 o superior (probado con Python 3.14, pandas 3.1.2,
Streamlit 1.68.0 y openpyxl 3.1.5).

```bash
git clone https://github.com/Dominguezkev/dashboard-ventas.git
cd dashboard-ventas

# Entorno virtual solo para este proyecto
python3 -m venv .venv
source .venv/bin/activate          # En Windows: .venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

Se abre en `http://localhost:8501`. La app pesa poco y no necesita base de datos.

### Datos de ejemplo

`datos/ejemplo.xlsx` ya está en el repo y se regenera con:

```bash
python crear_ejemplo.py
```

Crea 60 ventas inventadas (una cada 3 días, de enero a junio de 2026) de Yerba,
Azúcar y Harina. Si no se sube ningún archivo, la app usa este Excel.

## Formato del Excel

El archivo debe ser `.xlsx`, con los encabezados en la primera fila de la primera
hoja. Las columnas necesarias son:

| Columna    | Contenido                                                        |
|------------|------------------------------------------------------------------|
| `fecha`    | Fecha de la venta (fecha de Excel o texto `DD/MM/AAAA`; también acepta `AAAA-MM-DD`) |
| `producto` | Nombre del producto                                              |
| `monto`    | Importe numérico de la venta (sin símbolos de moneda)            |

Los encabezados pueden venir con mayúsculas o espacios sobrantes (`" Fecha "`,
`"MONTO"`): se normalizan a minúsculas y sin espacios. Las columnas extra se
conservan y salen en la descarga, pero no se usan en los gráficos.

### Cómo se limpian los datos

- **Fecha:** se interpreta con día primero (`01/02/2026` es 1 de febrero). Si no
  se puede interpretar, la fila se descarta.
- **Producto:** se le sacan los espacios de los costados. Si queda vacío, la fila
  se descarta.
- **Monto:** se convierte a número. Si la celda está vacía o dice algo que no es
  un número (por ejemplo `"abc"`), la fila se descarta. Un monto `0` es una venta
  válida.
- Al pie del uploader se muestra **"Filas descartadas: N"** para que el usuario
  sepa cuántas filas quedaron afuera.

### Casos probados

- Celdas vacías en fecha, producto o monto.
- Fechas mal escritas o imposibles (`32/13/2026`, `"fecha mal escrita"`).
- Montos no numéricos y monto cero.
- Archivo con encabezados pero sin filas de datos.
- Archivo con filas, pero todas inválidas.
- Archivo que no es un Excel válido o está dañado.
- Excel sin encabezados.
- Columnas faltantes (se listan las que faltan y las que se encontraron).
- Filtro de productos vacío o rango de fechas invertido (la app avisa y no calcula).

## Filtros y descarga

En la barra lateral se elige el rango **Desde / Hasta** y los **productos**.
Todo lo que se ve en pantalla (indicadores, gráficos y descarga) corresponde a
las ventas filtradas. El botón **"Descargar datos filtrados"** genera un `.xlsx`
en memoria con las columnas `Fecha`, `Producto` y `Monto` (más las columnas extra
que tuviera el archivo original). Si no hay ventas para los filtros elegidos, el
botón queda deshabilitado. Al subir otro archivo, los filtros vuelven a su valor
inicial (todo el rango de fechas y todos los productos).

## Tests

Los tests cubren la limpieza y los cálculos, sin levantar la interfaz:

```bash
pip install -r requirements-dev.txt
pytest
```

Son 9 tests: normalización y validación de columnas, filas inválidas y su
conteo, interpretación de fechas con día primero, monto cero, ticket promedio
(incluido el caso sin ventas), Excel sin filas, todas las filas inválidas,
filtros por fecha y producto, y ida y vuelta de la descarga en Excel.

## Estructura

```
dashboard-ventas/
├── app.py                  # interfaz Streamlit
├── limpieza.py             # validación, limpieza, filtros, ticket y Excel
├── crear_ejemplo.py        # genera los datos inventados
├── datos/ejemplo.xlsx      # 60 ventas inventadas para la demo
├── tests/test_limpieza.py  # tests de limpieza y cálculos
├── capturas/               # capturas para el README y Workana
├── .streamlit/config.toml  # tema y barra de herramientas mínima
├── requirements.txt        # pandas, streamlit, openpyxl
└── requirements-dev.txt    # pytest
```

`app.py` solo se ocupa de la pantalla; la lógica está en `limpieza.py` para
poder testearla y reutilizarla.

## Publicar en Streamlit Community Cloud

1. Subir el repo a GitHub (público).
2. Entrar a [share.streamlit.io](https://share.streamlit.io) con la cuenta de
   GitHub y elegir **New app**.
3. Seleccionar el repositorio `dashboard-ventas`, rama `main` y archivo
   `app.py`. Streamlit instala solo lo que está en `requirements.txt`.
4. **Ojo con la demo gratuita:** si pasa 12 horas sin visitas, la app se duerme.
   Antes de mandar el link a un cliente, abrirla para que despierte.

## Para adaptar a un cliente

- Pedir siempre un **archivo de muestra sin datos sensibles** antes de dar precio
  y plazo: los Excel reales suelen traer celdas combinadas, títulos arriba de los
  encabezados, fechas como texto o nombres de columnas distintos.
- Si el consolidado usa otros encabezados (por ejemplo `Fecha de venta`,
  `Importe`), se agrega un mapeo en `limpieza.py` antes de validar.
- En la demo pública usar siempre **datos inventados**, nunca los del cliente.
