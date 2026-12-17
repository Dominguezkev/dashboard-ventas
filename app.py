from pathlib import Path

import pandas as pd
import streamlit as st

from limpieza import (
    ColumnasFaltantesError,
    a_excel_bytes,
    filtrar_datos,
    limpiar_datos,
    normalizar_columnas,
    ticket_promedio,
    validar_columnas,
)

RUTA_EJEMPLO = Path(__file__).parent / "datos" / "ejemplo.xlsx"
MIME_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

st.set_page_config(page_title="Tablero de ventas", page_icon="📊", layout="wide")
st.title("Tablero de ventas")
st.caption(
    "Subí un Excel con las columnas fecha, producto y monto. "
    "Si no subís nada, se usan datos de ejemplo."
)

archivo = st.file_uploader("Subí tu Excel", type=["xlsx"])

try:
    origen = archivo if archivo is not None else RUTA_EJEMPLO
    df = pd.read_excel(origen)
except Exception:
    st.error(
        "No pude leer el Excel. Revisá que sea un archivo .xlsx válido "
        "y que tenga los encabezados en la primera fila."
    )
    st.stop()

df = normalizar_columnas(df)

try:
    validar_columnas(df)
except ColumnasFaltantesError as error:
    st.error(str(error))
    encontradas = ", ".join(str(columna) for columna in df.columns)
    if encontradas:
        st.caption(f"Columnas encontradas en el archivo: {encontradas}")
    st.stop()

limpio, descartadas = limpiar_datos(df)
st.caption(f"Filas descartadas: {descartadas}")

# Los filtros se reinician al subir otro archivo (o al volver al ejemplo).
id_origen = getattr(archivo, "file_id", None) or "ejemplo"

with st.sidebar:
    st.header("Filtros")
    if limpio.empty:
        filtrado = limpio
        st.caption("No hay ventas para filtrar.")
    else:
        fecha_min = limpio["fecha"].min().date()
        fecha_max = limpio["fecha"].max().date()
        desde = st.date_input(
            "Desde",
            value=fecha_min,
            min_value=fecha_min,
            max_value=fecha_max,
            format="DD/MM/YYYY",
            key=f"fecha_desde_{id_origen}",
        )
        hasta = st.date_input(
            "Hasta",
            value=fecha_max,
            min_value=fecha_min,
            max_value=fecha_max,
            format="DD/MM/YYYY",
            key=f"fecha_hasta_{id_origen}",
        )
        if desde > hasta:
            st.error("La fecha «Desde» no puede ser posterior a «Hasta».")
            st.stop()

        productos = sorted(limpio["producto"].unique().tolist())
        elegidos = st.multiselect(
            "Productos",
            options=productos,
            default=productos,
            placeholder="Elegí uno o más productos",
            key=f"productos_{id_origen}",
        )
        filtrado = filtrar_datos(limpio, desde=desde, hasta=hasta, productos=elegidos)
        st.divider()

    datos_descarga = filtrado.rename(
        columns={"fecha": "Fecha", "producto": "Producto", "monto": "Monto"}
    )
    st.download_button(
        "Descargar datos filtrados",
        data=a_excel_bytes(datos_descarga) if not filtrado.empty else b"",
        file_name="ventas_filtradas.xlsx",
        mime=MIME_XLSX,
        disabled=filtrado.empty,
        use_container_width=True,
    )
    st.caption("Excel con las ventas que cumplen los filtros.")

total = float(filtrado["monto"].sum()) if not filtrado.empty else 0.0
cantidad = len(filtrado)
promedio = ticket_promedio(filtrado)

col1, col2, col3 = st.columns(3)
col1.metric("Total vendido", f"${total:,.0f}")
col2.metric("Cantidad de ventas", f"{cantidad:,}")
col3.metric(
    "Ticket promedio",
    f"${promedio:,.0f}" if promedio is not None else "—",
    help="Total vendido dividido por la cantidad de ventas.",
)

if df.empty:
    st.info("El archivo no tiene filas de datos. Los indicadores quedan en cero.")
elif limpio.empty:
    st.info(
        "No quedaron filas válidas después de la limpieza. "
        "Revisá las fechas, los productos y los montos."
    )
elif filtrado.empty:
    st.info("No hay ventas que coincidan con los filtros elegidos.")

if not filtrado.empty:
    por_producto = (
        filtrado.groupby("producto")["monto"]
        .sum()
        .sort_values(ascending=False)
        .rename_axis("Producto")
        .rename("Total vendido")
    )
    por_mes = (
        filtrado.groupby(filtrado["fecha"].dt.strftime("%Y-%m"))["monto"]
        .sum()
        .sort_index()
        .rename_axis("Mes")
        .rename("Total vendido")
    )

    col_grafico_productos, col_grafico_meses = st.columns(2)
    with col_grafico_productos:
        st.subheader("Ventas por producto")
        st.bar_chart(por_producto, sort=False, color="#0F766E", height=360)
    with col_grafico_meses:
        st.subheader("Ventas por mes")
        st.line_chart(por_mes, color="#2563EB", height=360)
