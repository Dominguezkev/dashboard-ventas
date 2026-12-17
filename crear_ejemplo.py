"""Genera datos/ejemplo.xlsx con 60 ventas inventadas para la demo."""

from pathlib import Path

import pandas as pd

RUTA_EJEMPLO = Path(__file__).parent / "datos" / "ejemplo.xlsx"


def main() -> None:
    # 60 ventas inventadas, una cada 3 días
    df = pd.DataFrame(
        {
            "fecha": pd.date_range("2026-01-01", periods=60, freq="3D"),
            "producto": ["Yerba", "Azúcar", "Harina"] * 20,
            "monto": [1500 + i * 40 for i in range(60)],
        }
    )
    RUTA_EJEMPLO.parent.mkdir(parents=True, exist_ok=True)
    df.to_excel(RUTA_EJEMPLO, index=False)
    print(f"Listo: {len(df)} ventas en {RUTA_EJEMPLO}")


if __name__ == "__main__":
    main()
