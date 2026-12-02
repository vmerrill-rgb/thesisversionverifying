# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19
# .6
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %%
pip install jupytext 

# %%
# ! pip install jupytext

# %%
# ! pip install jupytext ipykernel

# %%
# ! jupytext --set-formats ipynb,py:percent notebook.ipynb
# ! jupytext --sync notebook.ipynb

# %%
# ! jupytext --to py:percent notebook.ipynb

# %%
pip install pyyaml

# %%
pip install --upgrade pip

# %% [markdown]
# # Procesamiento de datos de Diputados (2017 y 2025) y match con ideología del Congreso
#
# Este notebook:
#
# 1. Importa los dos datasets de resultados electorales de Diputados (2017 y 2025).
# 2. Para cada uno, se queda solo con: las dos primeras columnas, la última columna (`Cargo`), y las columnas `Nombres`, `Primer apellido`, `Segundo apellido` (que se concatenan en una sola columna `Name`).
# 3. Agrega una columna `Period` con el valor `period_4` para el dataset de 2017 y `period_6` para el de 2025.
# 4. Filtra las filas donde `Cargo == "DIPUTADO"`.
# 5. Colapsa a una fila por persona (por `Name` + `Period`), ya que cada diputado aparece repetido una vez por comuna.
# 6. Hace el merge con el dataset central `ideologia_congreso_chile_2002_2026_long_format` usando `Period` y `Name` (permitiendo que un mismo Name+Period pueda parear una o más veces).
#
# **Nota:** Ajusta las rutas de los archivos en la celda de configuración si no coinciden con tu estructura de carpetas local.

# %% [markdown]
# ## 0. Configuración

# %%
import pandas as pd
from pathlib import Path

# --- Ajusta esta ruta a la carpeta donde tienes tus archivos ---
DATA_DIR = Path(r"C:\Users\merri\OneDrive - Universidad de Chile\'26\Seminario de Investigacion\Evidence and estimations")

FILE_2013 = DATA_DIR / "2013_11_Diputados_Datos_Eleccion.xlsx"
FILE_2025 = DATA_DIR / "2025_11_Diputados_Datos_Eleccion_v2.xlsx"
FILE_IDEOLOGIA = DATA_DIR / "ideologia_congreso_chile_2002_2026_long_format.csv"

# Nombre de la hoja donde están los resultados por comuna (confirmado en ambos archivos)
SHEET_NAME = "Votación por comuna"

# Los encabezados reales están en la fila 7 del archivo (índice 6, 0-based)
HEADER_ROW = 6

# Columnas de nombre a concatenar, en orden
NAME_COLS = ["Nombres", "Primer apellido", "Segundo apellido"]

# Columna que marca el cargo, y el valor que nos interesa
CARGO_COL = "Cargo"
CARGO_VALUE = "DIPUTADO"


# %% [markdown]
# ## 1. Función de importación y limpieza
#
# Se define una función reutilizable que:
# - Lee el Excel usando la fila de encabezado correcta.
# - Se queda solo con las 2 primeras columnas + `Nombres`, `Primer apellido`, `Segundo apellido` + `Cargo`.
# - Crea la columna `Period`.
# - Filtra por `Cargo == "DIPUTADO"`.
# - Concatena los nombres en una columna `Name`.
# - Colapsa a una fila por persona (`Name` + `Period`).

# %%
def cargar_dataset_diputados(filepath: Path, period_value: str, sheet_name: str = SHEET_NAME) -> pd.DataFrame:
    """
    Importa un dataset de resultados de Diputados y lo deja listo para el merge.

    Pasos:
      1. Lee la hoja indicada, usando la fila 7 (índice 6) como encabezado.
      2. Selecciona: las 2 primeras columnas + Nombres/Primer apellido/Segundo apellido + la última columna (Cargo).
      3. Agrega la columna 'Period' con el valor entregado (period_4 / period_6).
      4. Filtra solo las filas donde Cargo == 'DIPUTADO'.
      5. Concatena Nombres + Primer apellido + Segundo apellido en una columna 'Name'.
      6. Colapsa a una fila por persona (Name + Period), ya que cada diputado
         aparece repetido una vez por cada comuna de su distrito.
    """
    # 1. Leer el archivo completo con los encabezados correctos
    df_raw = pd.read_excel(filepath, sheet_name=sheet_name, header=HEADER_ROW)

    # 2. Identificar las 2 primeras columnas y la última columna del archivo ORIGINAL
    primeras_dos = list(df_raw.columns[:2])
    ultima_col = df_raw.columns[-1]

    columnas_necesarias = primeras_dos + NAME_COLS + [ultima_col]
    faltantes = [c for c in columnas_necesarias if c not in df_raw.columns]
    if faltantes:
        raise ValueError(f"Faltan columnas esperadas en {filepath.name}: {faltantes}")

    df = df_raw[columnas_necesarias].copy()

    # 3. Agregar columna Period
    df["Period"] = period_value

    # 4. Filtrar solo DIPUTADO en la última columna (Cargo)
    df = df[df[ultima_col].astype(str).str.strip().str.upper() == CARGO_VALUE]

    # 5. Concatenar nombres -> columna Name
    df["Name"] = (
        df[NAME_COLS]
        .fillna("")
        .astype(str)
        .apply(lambda row: " ".join(x.strip() for x in row if x.strip() != ""), axis=1)
        .str.strip()
        .str.upper()
    )

    # Reordenar columnas: primeras dos originales, Name, Period, Cargo
    df = df[primeras_dos + ["Name", "Period", ultima_col]]

    # 6. Colapsar a una fila por persona (Name + Period)
    #    Cada diputado aparece repetido una vez por comuna; nos quedamos con un registro único.
    df_unico = df.drop_duplicates(subset=["Name", "Period"]).reset_index(drop=True)

    return df_unico


# %% [markdown]
# ## 2. Cargar los dos datasets de Diputados

# %%
df_2013 = cargar_dataset_diputados(FILE_2013, period_value="period_4")
df_2025 = cargar_dataset_diputados(FILE_2025, period_value="period_6")

print("2013 ->", df_2013.shape)
display(df_2013.head())

print("2025 ->", df_2025.shape)
display(df_2025.head())

# %% [markdown]
# ## 3. Unir ambos datasets de Diputados en uno solo

# %%
df_diputados = pd.concat([df_2013, df_2025], ignore_index=True)
print("Diputados combinados ->", df_diputados.shape)
display(df_diputados.head())
display(df_diputados["Period"].value_counts())

# %% [markdown]
# ## 4. Cargar el dataset central de ideología del Congreso

# %%
df_ideologia = pd.read_csv(FILE_IDEOLOGIA)

print("Ideología congreso ->", df_ideologia.shape)
display(df_ideologia.head())
print(df_ideologia.columns.tolist())


# %% [markdown]
# ## 5. Match por `Period` y `Name`
#
# Se normaliza el texto de `Name` en ambos datasets (mayúsculas, espacios) antes de aplicar el merge para evitar errores de emparejamiento por formato. El merge es tipo `inner` con `df_ideologia` como base para permitir que un mismo `Name`+`Period` pueda parear una o más veces (por ejemplo si el dataset central tiene múltiples registros por legislatura para la misma persona).

# %%
def normalizar_texto(s: pd.Series) -> pd.Series:
    return (
        s.astype(str)
        .str.strip()
        
        .str.upper()
        .str.normalize("NFKD")
        .str.encode("ascii", errors="ignore")
        .str.decode("utf-8")
        .str.replace(r"\s+", " ", regex=True)
    )

df_diputados["Name_norm"] = normalizar_texto(df_diputados["Name"])
df_ideologia["Name_norm"] = normalizar_texto(df_ideologia["Name"])

df_diputados["Period"] = df_diputados["Period"].astype(str).str.strip()
df_ideologia["Period"] = df_ideologia["Period"].astype(str).str.strip()

df_match = df_ideologia.merge(
    df_diputados.drop(columns=["Name"]).rename(columns={"Name_norm": "Name_norm"}),
    on=["Period", "Name_norm"],
    how="left",
    suffixes=("", "_diputados"),
)


# %%
# ... existing code ...

def check_names_match_period(file_path):
    with open(file_path, 'r') as file:
        content = file.read()
        # Assuming the names are in a specific format, e.g., "Name: John Doe"
        name_pattern = r"Name: (\w+ \w+)"
        matches = re.findall(name_pattern, content)
        
        if matches:
            for name in matches:
                if not name.endswith('.'):
                    print(f"Name '{name}' does not end with a period.")
                    return False
            print("All names end with a period.")
            return True
        else:
            print("No names found in the file.")
            return False

# Example usage
file_path = 'path/to/your/file.txt'
check_names_match_period(file_path)

# ... existing code ...

# %%
# Count non-NA dim_ideology values by period
display(
    df_match.groupby("Period", dropna=False)["dim_ideology"]
    .count()
    .rename("Non_NA_dim_ideology")
    .reset_index()
)

# %%
display(df_match.tail(20))

# %% [markdown]
# ## 6. Diagnóstico rápido del match
#
# Revisa cuántos registros del dataset central efectivamente parearon, y cuáles `Name` de diputados no encontraron coincidencia (útil para detectar diferencias de formato en los nombres).

# %%

col_en_match = col_diputados_referencia if col_diputados_referencia in df_match.columns else f"{col_diputados_referencia}_diputados"

n_pareados = df_match[col_en_match].notna().sum()
n_total = len(df_match)
print(f"Registros pareados: {n_pareados} / {n_total}")

nombres_diputados_sin_match = set(df_diputados["Name_norm"]) - set(
    df_match.loc[df_match[col_en_match].notna(), "Name_norm"]
)
print(f"Nombres de diputados sin match en ideología: {len(nombres_diputados_sin_match)}")
sorted(nombres_diputados_sin_match)[:20]

# %%
# Step 1: Rename columns
df_diputados.rename(columns={'period_4': 'Periodo_4', 'period_6': 'Periodo_6'}, inplace=True)
df_ideologia.rename(columns={'period_4': 'Periodo_4', 'period_6': 'Periodo_6'}, inplace=True)

# Step 2: Normalize names
def normalize_name(name):
    return name.title()

df_diputados['Name'] = df_diputados['Name'].apply(normalize_name)
df_ideologia['Name'] = df_ideologia['Name'].apply(normalize_name)

# Step 3: Merge DataFrames
merged_df = pd.merge(df_diputados, df_ideologia, on='Period')

# Step 4: Save to CSV (optional)
merged_df.to_csv('merged_diputados_ideologia.csv', index=False)

# %% [markdown]
# ## 7. Guardar resultado final

# %%
OUTPUT_PATH = DATA_DIR / "match_ideologia_diputados.xlsx"
df_match.to_excel(OUTPUT_PATH, index=False)
print(f"Guardado en: {OUTPUT_PATH.resolve()}")

# %%
# Check for missing values
print(merged_df.isnull().sum())

# Check for duplicate rows
print(merged_df.duplicated().sum())

# %%
# Check data types
print(merged_df.dtypes)
# Check for consistency in data formats (e.g., dates, numbers)
# Example: Check if dates are in the correct format
merged_df['Period'] = pd.to_datetime(merged_df['Period'], errors='coerce')
print(merged_df['Period'].isnull().sum())

# %%
# Check if all relevant data is included
# Example: Check if all periods are present in both DataFrames
periods_in_diputados = df_diputados['Period'].unique()
periods_in_ideologia = df_ideologia['Period'].unique()
print("Periods in df_diputados:", periods_in_diputados)
print("Periods in df_ideologia:", periods_in_ideologia)
print("Common periods:", set(periods_in_diputados) & set(periods_in_ideologia))

# %%
# Example: Check if the names are correctly normalized
print(merged_df['Name'].head())


# Example: Check if the data is accurately represented
# Example: Check if the values in 'Periodo_4' and 'Periodo_6' are consistent
print(merged_df[['Periodo_4', 'Periodo_6']].head())

# %%
