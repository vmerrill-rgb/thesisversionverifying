# ---
# jupyter:
#   jupytext:
#     cell_metadata_filter: -all
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
# ---

# %%
"""Genera una tabla LaTeX (booktabs) del índice MAD regional (2010–2026)."""
from __future__ import annotations

# %%
from pathlib import Path

# %%
import pandas as pd

# %%
RESULTS_DIR = Path("polarizacion_legislativa_chile_codigo_datos/resultados")
OUT_PATH = Path("output/tables/mad_por_region.tex")

# %%
PERIOD_COLS = [
    ("Periodo_3", "2010--14"),
    ("Periodo_4", "2014--18"),
    ("Periodo_5", "2018--22"),
]

# %%
REGION_ORDER = [
    "Arica y Parinacota",
    "Tarapacá",
    "Antofagasta",
    "Atacama",
    "Coquimbo",
    "Valparaíso",
    "Metropolitana",
    "O’Higgins",
    "Maule",
    "Biobío y Ñuble",
    "La Araucanía",
    "Los Ríos",
    "Los Lagos",
    "Aysén",
    "Magallanes",
]


# %%
def _escape_tex(text: str) -> str:
    return text.replace("’", "'")


# %%
def _fmt(val: float) -> str:
    return "---" if pd.isna(val) else f"{val:.4f}"


# %%
def build_table(
    reg_df: pd.DataFrame,
    nat_df: pd.DataFrame,
    atribucion: str = "salida_fechada",
) -> str:
    """Construye el código LaTeX con booktabs para la tabla regional de MAD."""
    reg = reg_df[reg_df["atribucion"] == atribucion].copy()
    nat = nat_df[nat_df["atribucion"] == atribucion].copy()

    periods = [p for p, _ in PERIOD_COLS]
    unw = reg.pivot(
        index="Region_armonizada", columns="Period", values="mad_party_normalized"
    ).reindex(index=REGION_ORDER, columns=periods)
    wgt = reg.pivot(
        index="Region_armonizada",
        columns="Period",
        values="mad_ponderado_normalizado",
    ).reindex(index=REGION_ORDER, columns=periods)

    support = (
        reg.groupby("Region_armonizada")["publicable_directo_regla"]
        .all()
        .reindex(REGION_ORDER)
    )
    panel_a = [r for r in REGION_ORDER if bool(support.loc[r])]
    panel_b = [r for r in REGION_ORDER if not bool(support.loc[r])]

    nat_unw = nat.set_index("Period")["mad_party_normalized"].reindex(periods)
    nat_wgt = nat.set_index("Period")["mad_ponderado_normalizado"].reindex(periods)

    def format_row(label: str, u_vals: pd.Series, w_vals: pd.Series) -> str:
        cells = [_escape_tex(label)]
        cells.extend(_fmt(u_vals[p]) for p in periods)
        cells.extend(_fmt(w_vals[p]) for p in periods)
        return "    " + " & ".join(cells) + r" \\"

    period_headers = " & ".join(lbl for _, lbl in PERIOD_COLS)
    lines = [
        r"\begin{table}[htbp]",
        r"  \centering",
        r"  \caption{Polarizaci\'on legislativa por regi\'on armonizada: \'indice MAD normalizado (2010--2026)}",
        r"  \label{tab:mad_regional}",
        r"  \footnotesize",
        r"  \setlength{\tabcolsep}{4.5pt}",
        r"  \begin{tabular}{lcccccccc}",
        r"    \toprule",
        r"    & \multicolumn{4}{c}{MAD no ponderado normalizado} & \multicolumn{4}{c}{MAD ponderado normalizado} \\",
        r"    \cmidrule(lr){2-5} \cmidrule(lr){6-9}",
        f"    Regi\\'on & {period_headers} & {period_headers} \\\\",
        r"    \midrule",
        r"    \multicolumn{9}{l}{\textit{Panel A. Regiones del panel com\'un (soporte directo)}} \\",
    ]
    for r in panel_a:
        lines.append(format_row(r, unw.loc[r], wgt.loc[r]))

    lines.extend(
        [
            r"    \midrule",
            r"    \multicolumn{9}{l}{\textit{Panel B. Regiones con soporte limitado (interpretaci\'on cautelosa)}} \\",
        ]
    )
    for r in panel_b:
        lines.append(format_row(r, unw.loc[r], wgt.loc[r]))

    lines.extend(
        [
            r"    \midrule",
            format_row("Nacional", nat_unw, nat_wgt),
            r"    \bottomrule",
            r"  \end{tabular}",
            r"  \begin{minipage}{\linewidth}",
            r"    \vspace{4pt}",
            r"    \scriptsize",
            r"    \textit{Notas:} C\'alculos sobre la atribuci\'on partidaria fechada (\texttt{salida\_fechada}) con base en \texttt{indices\_regionales.csv} e \texttt{indices\_nacionales.csv} ($N = 564$ observaciones diputado-per\'iodo). El MAD no ponderado promedia $\lvert c_g - \bar{c}\rvert$ entre centroides partidarios; el MAD ponderado promedia $s_g \lvert c_g - \mu\rvert$ seg\'un las cuotas regionales de diputados. Ambos se dividen por el semirrango ideol\'ogico com\'un $R = 1.735836$. Biob\'io y \~Nuble se agrupan en una sola unidad armonizada en los cuatro per\'iodos. El Panel~A re\'une las siete regiones que cumplen simult\'aneamente $n \ge 8$, cobertura $\ge 85\%$, al menos dos partidos con $n \ge 2$ y cambio m\'aximo leave-one-out en Dalton $\le 0.12$ en los cuatro per\'iodos. \textsuperscript{a}Per\'iodo 2022--26 con corte de votaciones en junio de 2025.",
            r"  \end{minipage}",
            r"\end{table}",
        ]
    )
    return "\n".join(lines) + "\n"


# %%
def main() -> None:
    reg_df = pd.read_csv(RESULTS_DIR / "indices_regionales.csv")
    nat_df = pd.read_csv(RESULTS_DIR / "indices_nacionales.csv")
    tex = build_table(reg_df, nat_df, atribucion="salida_fechada")
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(tex, encoding="utf-8")
    print(f"Tabla escrita en {OUT_PATH}")


# %%
if __name__ == "__main__":
    main()
