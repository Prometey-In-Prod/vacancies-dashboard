"""
Интерактивный дашборд по вакансиям на Plotly.

Что делает:
    1. Читает data/vacancies.csv (результат parser.py).
    2. Строит 4 интерактивные панели: топ регионов, распределение зарплат,
       медианная зарплата по регионам, распределение по графику работы.
    3. Сохраняет:
       - data/dashboard.html  — интерактивный дашборд (открывается в браузере);
       - data/dashboard.png   — статичная картинка для README.

Запуск:
    python dashboard.py
"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

sys.stdout.reconfigure(encoding="utf-8")

CSV_PATH = Path("data/vacancies.csv")
HTML_PATH = Path("data/dashboard.html")
PNG_PATH = Path("data/dashboard.png")

TOP_N = 10                      # сколько регионов показывать
MIN_VACANCIES_PER_REGION = 5   # минимум вакансий в регионе для медианы зарплат

# Единая цветовая палитра дашборда.
COLORS = {"count": "#1c7ed6", "salary": "#0ca678", "hist": "#7048e8", "sched": "#f76707"}


def load_data(path: Path) -> pd.DataFrame:
    """Читает CSV и добавляет колонку salary_avg (оценка зарплаты одним числом)."""
    if not path.exists():
        raise FileNotFoundError(
            f"Файл {path} не найден. Сначала запусти parser.py, чтобы собрать данные."
        )
    df = pd.read_csv(path)
    # 0 в границах зарплаты считаем «не указано».
    bounds = df[["salary_from", "salary_to"]].replace(0, pd.NA)
    df["salary_avg"] = bounds.mean(axis=1)
    return df


def build_dashboard(df: pd.DataFrame) -> go.Figure:
    """Собирает фигуру из 4 панелей."""
    # --- Данные для панелей ---
    region_counts = df["region"].value_counts().head(TOP_N).sort_values()

    counts = df["region"].value_counts()
    big_regions = counts[counts >= MIN_VACANCIES_PER_REGION].index
    region_median = (
        df[df["region"].isin(big_regions)]
        .groupby("region")["salary_avg"]
        .median()
        .dropna()
        .sort_values()
        .tail(TOP_N)
    )

    schedule_counts = df["schedule"].value_counts().head(6)

    # --- Сетка 2x2 ---
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(
            "Топ регионов по числу вакансий",
            "Распределение зарплат, ₽",
            "Медианная зарплата по регионам, ₽",
            "Вакансии по графику работы",
        ),
        horizontal_spacing=0.18,
        vertical_spacing=0.15,
    )

    # (1,1) Топ регионов по числу вакансий — горизонтальный бар.
    fig.add_trace(
        go.Bar(
            x=region_counts.values,
            y=region_counts.index,
            orientation="h",
            marker_color=COLORS["count"],
            hovertemplate="%{y}: %{x} вакансий<extra></extra>",
        ),
        row=1, col=1,
    )

    # (1,2) Распределение зарплат — гистограмма.
    fig.add_trace(
        go.Histogram(
            x=df["salary_avg"].dropna(),
            nbinsx=30,
            marker_color=COLORS["hist"],
            hovertemplate="%{x:,.0f} ₽: %{y} вакансий<extra></extra>",
        ),
        row=1, col=2,
    )

    # (2,1) Медианная зарплата по регионам — горизонтальный бар.
    fig.add_trace(
        go.Bar(
            x=region_median.values,
            y=region_median.index,
            orientation="h",
            marker_color=COLORS["salary"],
            hovertemplate="%{y}: %{x:,.0f} ₽<extra></extra>",
        ),
        row=2, col=1,
    )

    # (2,2) Вакансии по графику работы — вертикальный бар.
    fig.add_trace(
        go.Bar(
            x=schedule_counts.index,
            y=schedule_counts.values,
            marker_color=COLORS["sched"],
            hovertemplate="%{x}: %{y} вакансий<extra></extra>",
        ),
        row=2, col=2,
    )

    fig.update_layout(
        title_text="Дашборд по вакансиям (источник: «Работа России» / Trudvsem)",
        title_font_size=20,
        showlegend=False,
        height=820,
        width=1200,
        template="plotly_white",
        margin=dict(t=90, l=60, r=40, b=60),
    )
    return fig


def save_outputs(fig: go.Figure) -> None:
    """Сохраняет интерактивный HTML и статичную PNG-превью."""
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(HTML_PATH, include_plotlyjs="cdn")
    print(f"Интерактивный дашборд сохранён: {HTML_PATH}")

    # PNG нужен для README. Требует пакет kaleido (см. requirements.txt).
    try:
        fig.write_image(PNG_PATH, scale=2)
        print(f"Превью сохранено: {PNG_PATH}")
    except Exception as e:
        print(f"PNG не сохранён (нужен пакет kaleido): {e}")


def main() -> None:
    df = load_data(CSV_PATH)
    print(f"Загружено вакансий: {len(df)} | с зарплатой: {df['salary_avg'].notna().sum()}")
    fig = build_dashboard(df)
    save_outputs(fig)


if __name__ == "__main__":
    main()
