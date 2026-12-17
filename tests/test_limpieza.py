from datetime import date
from io import BytesIO

import pandas as pd
import pytest

from limpieza import (
    ColumnasFaltantesError,
    a_excel_bytes,
    filtrar_datos,
    limpiar_datos,
    normalizar_columnas,
    ticket_promedio,
    validar_columnas,
)


def preparar(registros: dict) -> pd.DataFrame:
    """Arma el DataFrame y le normaliza las columnas, como hace la app."""
    return normalizar_columnas(pd.DataFrame(registros))


def test_normalizar_y_validar_columnas():
    df = preparar({" Fecha ": ["31/01/2026"], "PRODUCTO": ["Yerba"], "Monto": [1500]})

    assert list(df.columns) == ["fecha", "producto", "monto"]
    validar_columnas(df)  # no lanza error

    incompleto = pd.DataFrame({"fecha": [], "monto": []})
    with pytest.raises(ColumnasFaltantesError) as error:
        validar_columnas(incompleto)

    assert error.value.faltantes == ["producto"]
    assert str(error.value) == "Faltan columnas: producto"

    sin_nada = pd.DataFrame({"vendido": []})
    with pytest.raises(ColumnasFaltantesError) as error:
        validar_columnas(sin_nada)
    assert str(error.value) == "Faltan columnas: fecha, monto, producto"


def test_limpiar_descarta_filas_invalidas_y_cuenta_cuantas():
    df = preparar(
        {
            "fecha": [
                "31/01/2026",  # válida
                "",  # celda vacía
                "fecha mal escrita",
                "2026-02-03",  # válida aunque venga en otro formato
                "01/02/2026",  # sin monto
                "05/02/2026",  # producto en blanco
            ],
            "producto": ["Yerba", "Azúcar", "Harina", "  Harina  ", "Yerba", "   "],
            "monto": ["1500", "2000", "no es un número", 300.5, "", 0],
        }
    )

    limpio, descartadas = limpiar_datos(df)

    assert descartadas == 4
    assert list(limpio["producto"]) == ["Yerba", "Harina"]
    assert list(limpio["monto"]) == [1500, 300.5]
    assert list(limpio["fecha"].dt.date) == [date(2026, 1, 31), date(2026, 2, 3)]


def test_fecha_se_interpreta_con_dia_primero():
    df = preparar({"fecha": ["01/02/2026"], "producto": ["Yerba"], "monto": [100]})

    limpio, descartadas = limpiar_datos(df)

    assert descartadas == 0
    assert limpio.loc[0, "fecha"].date() == date(2026, 2, 1)


def test_monto_cero_es_una_venta_valida():
    df = preparar({"fecha": ["01/02/2026"], "producto": ["Yerba"], "monto": [0]})

    limpio, descartadas = limpiar_datos(df)

    assert descartadas == 0
    assert len(limpio) == 1
    assert ticket_promedio(limpio) == 0


def test_ticket_promedio_y_caso_sin_ventas():
    df = preparar(
        {
            "fecha": ["01/01/2026", "02/01/2026", "03/01/2026"],
            "producto": ["Yerba", "Azúcar", "Harina"],
            "monto": [100, 200, 301],
        }
    )
    limpio, _ = limpiar_datos(df)

    assert ticket_promedio(limpio) == pytest.approx(200.3333, abs=0.0001)

    sin_filas = limpio[limpio["producto"] == "Producto que no existe"]
    assert sin_filas.empty
    assert ticket_promedio(sin_filas) is None


def test_excel_sin_filas_no_rompe_la_limpieza(tmp_path):
    ruta = tmp_path / "sin_filas.xlsx"
    pd.DataFrame(columns=["fecha", "producto", "monto"]).to_excel(ruta, index=False)

    df = normalizar_columnas(pd.read_excel(ruta))
    validar_columnas(df)
    limpio, descartadas = limpiar_datos(df)

    assert limpio.empty
    assert descartadas == 0
    assert ticket_promedio(limpio) is None


def test_si_todas_las_filas_son_invalidas_queda_vacio():
    df = preparar(
        {
            "fecha": ["32/13/2026", "", "otra fecha mala"],
            "producto": ["Yerba", "Azúcar", "Harina"],
            "monto": [100, 200, 300],
        }
    )

    limpio, descartadas = limpiar_datos(df)

    assert limpio.empty
    assert descartadas == 3
    assert ticket_promedio(limpio) is None


def test_filtrar_por_fechas_y_productos():
    df = preparar(
        {
            "fecha": ["01/01/2026", "10/01/2026", "20/01/2026", "01/02/2026"],
            "producto": ["Yerba", "Harina", "Yerba", "Harina"],
            "monto": [100, 200, 300, 400],
        }
    )
    limpio, _ = limpiar_datos(df)

    por_fecha = filtrar_datos(limpio, desde=date(2026, 1, 10), hasta=date(2026, 1, 20))
    assert list(por_fecha["monto"]) == [200, 300]

    por_producto = filtrar_datos(limpio, productos=["Yerba"])
    assert list(por_producto["monto"]) == [100, 300]

    combinado = filtrar_datos(
        limpio, desde=date(2026, 1, 10), hasta=date(2026, 1, 31), productos=["Yerba"]
    )
    assert list(combinado["monto"]) == [300]

    sin_seleccion = filtrar_datos(limpio, productos=[])
    assert sin_seleccion.empty

    sin_filtros = filtrar_datos(limpio)
    assert len(sin_filtros) == 4


def test_descarga_en_excel_mantiene_datos_y_formato_de_fecha():
    df = preparar(
        {
            "fecha": ["01/01/2026", "02/02/2026"],
            "producto": ["Yerba", "Harina"],
            "monto": [1500, 2000.5],
        }
    )
    limpio, _ = limpiar_datos(df)
    para_descargar = limpio.rename(
        columns={"fecha": "Fecha", "producto": "Producto", "monto": "Monto"}
    )

    contenido = a_excel_bytes(para_descargar)
    releido = pd.read_excel(BytesIO(contenido))

    assert list(releido.columns) == ["Fecha", "Producto", "Monto"]
    assert list(releido["Producto"]) == ["Yerba", "Harina"]
    assert list(releido["Monto"]) == [1500, 2000.5]
    assert list(pd.to_datetime(releido["Fecha"]).dt.date) == [
        date(2026, 1, 1),
        date(2026, 2, 2),
    ]
