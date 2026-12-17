"""Limpieza y cálculos del tablero de ventas.

Está separado de app.py para poder probarlo con pytest sin levantar Streamlit.
"""

from __future__ import annotations

import warnings
from datetime import date
from io import BytesIO

import pandas as pd

COLUMNAS_REQUERIDAS = ("fecha", "producto", "monto")


class ColumnasFaltantesError(ValueError):
    """El Excel no trae alguna de las columnas necesarias."""

    def __init__(self, faltantes: set[str]):
        self.faltantes = sorted(faltantes)
        super().__init__(f"Faltan columnas: {', '.join(self.faltantes)}")


def normalizar_columnas(df: pd.DataFrame) -> pd.DataFrame:
    """Pasa los encabezados a minúscula y les saca los espacios sobrantes."""
    normalizado = df.copy()
    normalizado.columns = [str(columna).strip().lower() for columna in df.columns]
    return normalizado


def validar_columnas(df: pd.DataFrame) -> None:
    """Lanza ColumnasFaltantesError si no están fecha, producto y monto."""
    faltan = set(COLUMNAS_REQUERIDAS) - set(df.columns)
    if faltan:
        raise ColumnasFaltantesError(faltan)


def convertir_fechas(serie: pd.Series) -> pd.Series:
    """Convierte fechas con día primero y rescata textos ISO (AAAA-MM-DD).

    pandas no mezcla bien ambos formatos en una misma columna: si ve
    "31/01/2026" y "2026-02-03" descarta la segunda. Por eso las fechas ISO
    se convierten aparte. Lo que no se puede interpretar queda como NaT.
    """
    if pd.api.types.is_datetime64_any_dtype(serie):
        return serie

    texto = serie.astype("string").str.strip()
    es_iso = texto.str.match(r"^\d{4}-\d{2}-\d{2}(?:[ T].*)?$").fillna(False).astype(bool)
    fechas_iso = pd.to_datetime(texto.where(es_iso), errors="coerce", format="ISO8601")
    with warnings.catch_warnings():
        # Si toda la columna tiene fechas inválidas, pandas avisa que no pudo
        # inferir el formato; para nosotros esas filas simplemente se descartan.
        warnings.filterwarnings("ignore", message="Could not infer format", category=UserWarning)
        fechas_resto = pd.to_datetime(serie.where(~es_iso), errors="coerce", dayfirst=True)
    return fechas_resto.where(~es_iso, fechas_iso)


def limpiar_datos(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Convierte fecha y monto y descarta las filas que no se pueden usar.

    Devuelve el DataFrame limpio y la cantidad de filas descartadas.
    Espera columnas ya normalizadas (ver normalizar_columnas).
    """
    limpio = df.copy()
    limpio["fecha"] = convertir_fechas(limpio["fecha"])
    limpio["monto"] = pd.to_numeric(limpio["monto"], errors="coerce")

    # Un producto vacío o con solo espacios no sirve como categoría.
    producto = limpio["producto"].astype("string").str.strip()
    limpio["producto"] = producto.mask(producto == "", pd.NA)

    limpio = limpio.dropna(subset=list(COLUMNAS_REQUERIDAS)).reset_index(drop=True)
    descartadas = len(df) - len(limpio)
    return limpio, descartadas


def ticket_promedio(df: pd.DataFrame) -> float | None:
    """Total vendido dividido la cantidad de ventas; None si no hay ventas."""
    if df.empty:
        return None
    return float(df["monto"].sum() / len(df))


def filtrar_datos(
    df: pd.DataFrame,
    desde: date | None = None,
    hasta: date | None = None,
    productos: list[str] | None = None,
) -> pd.DataFrame:
    """Filtra por rango de fechas (inclusive) y productos.

    Si un filtro queda en None, no se aplica. Una lista de productos vacía
    deja el resultado sin filas.
    """
    filtrado = df.copy()
    if desde is not None:
        filtrado = filtrado[filtrado["fecha"] >= pd.Timestamp(desde)]
    if hasta is not None:
        filtrado = filtrado[filtrado["fecha"] < pd.Timestamp(hasta) + pd.Timedelta(days=1)]
    if productos is not None:
        filtrado = filtrado[filtrado["producto"].isin(productos)]
    return filtrado.reset_index(drop=True)


def a_excel_bytes(df: pd.DataFrame, hoja: str = "ventas") -> bytes:
    """Convierte el DataFrame a un .xlsx en memoria para el botón de descarga."""
    salida = df.copy()
    if "fecha" in salida.columns:
        salida["fecha"] = pd.to_datetime(salida["fecha"]).dt.date
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        salida.to_excel(writer, index=False, sheet_name=hoja)
    return buffer.getvalue()
