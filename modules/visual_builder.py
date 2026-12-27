import matplotlib.pyplot as plt
import tempfile
from textwrap import fill
import numpy as np
import pandas as pd


def _choose_numeric_target(df: pd.DataFrame) -> str | None:
    preferred = ["cases", "deaths", "value", "count"]
    numeric_cols = list(df.select_dtypes(include=[np.number]).columns)
    for c in preferred:
        if c in numeric_cols:
            return c
    if not numeric_cols:
        return None
    # fallback: highest variance
    return max(numeric_cols, key=lambda c: float(np.nanvar(df[c].astype(float))))


def build_charts(df, chart_plan):
    chart_infos = []
    for chart in chart_plan:
        try:
            chart_type = str(chart.get('type', '')).lower()
            cols = chart.get('columns', []) or []
            title = chart.get('rationale', '') or f"{chart_type.title()}: {', '.join(cols)}"
            fig, ax = plt.subplots(figsize=(8.4, 4.6), dpi=140)
            accent = '#28634f'
            img_path = tempfile.mktemp(suffix=".png")

            if "line" in chart_type:
                # Expect a date column and an optional numeric target
                date_col = None
                target_col = None
                # Prefer explicit date column from cols, else common name
                for c in cols:
                    if c in df.columns:
                        date_col = c
                        break
                if date_col is None and 'date' in df.columns:
                    date_col = 'date'
                if date_col is None:
                    plt.close(fig)
                    continue
                if len(cols) >= 2:
                    target_col = cols[1]
                if target_col is None or target_col not in df.columns:
                    target_col = _choose_numeric_target(df)
                if target_col is None:
                    plt.close(fig)
                    continue
                tmp = df[[date_col, target_col]].copy()
                tmp[date_col] = pd.to_datetime(tmp[date_col], errors='coerce')
                tmp = tmp.dropna(subset=[date_col])
                if tmp.empty:
                    plt.close(fig)
                    continue
                tmp = tmp.groupby(date_col, as_index=False)[target_col].sum().sort_values(date_col)
                ax.plot(tmp[date_col], tmp[target_col], color=accent, linewidth=1.6)
                ax.set_xlabel(date_col)
                ax.set_ylabel(target_col)
                ax.set_title(title)

            elif "geographic" in chart_type or "map" in chart_type:
                # Fallback: state-level bar of metric if provided
                cat_col = None
                val_col = None
                for c in cols:
                    if c in df.columns and df[c].dtype == object:
                        cat_col = c
                    if c in df.columns and c != cat_col and pd.api.types.is_numeric_dtype(df[c]):
                        val_col = c
                if cat_col is None:
                    cat_col = 'state' if 'state' in df.columns else None
                if val_col is None:
                    val_col = _choose_numeric_target(df)
                if cat_col is None or val_col is None:
                    plt.close(fig)
                    continue
                tmp = df[[cat_col, val_col]].dropna()
                tmp = tmp.groupby(cat_col, as_index=False)[val_col].sum()
                tmp = tmp.sort_values(val_col, ascending=False).head(25)
                ax.bar(tmp[cat_col], tmp[val_col], color=accent)
                ax.tick_params(axis='x', labelrotation=65)
                ax.set_xlabel(cat_col)
                ax.set_ylabel(val_col)
                ax.set_title(title + " (bar fallback)")

            elif "bar" in chart_type:
                cat_col = cols[0]
                tmp = df[cat_col].astype(str).value_counts().head(12).sort_values()
                tmp.plot(kind='barh', ax=ax, color=accent)
                ax.set_xlabel('Rows')
                ax.set_ylabel(cat_col)
                ax.set_title(title)

            elif "hist" in chart_type:
                num_col = cols[0]
                df[num_col].astype(float).plot(kind='hist', bins=30, ax=ax, color=accent, alpha=0.75)
                ax.set_xlabel(num_col)
                ax.set_title(title)

            elif "scatter" in chart_type and len(cols) >= 2:
                xcol, ycol = cols[0], cols[1]
                tmp = df[[xcol, ycol]].dropna()
                # downsample if too large for speed
                if len(tmp) > 20000:
                    tmp = tmp.sample(20000, random_state=42)
                tmp.plot.scatter(x=xcol, y=ycol, ax=ax, color=accent, alpha=0.45)
                ax.set_xlabel(xcol)
                ax.set_ylabel(ycol)
                ax.set_title(title)

            elif "box" in chart_type:
                num_col = cols[0]
                df[num_col].plot(kind='box', ax=ax)
                ax.set_title(title)

            else:
                plt.close(fig)
                continue

            ax.set_title(fill(ax.get_title(), width=66), loc='left', color='#172c24', fontsize=12)
            ax.set_axisbelow(True)
            ax.grid(axis='x' if 'bar' in chart_type else 'y', color='#e3ebe5', linewidth=0.8)
            ax.spines[['top', 'right']].set_visible(False)
            fig.tight_layout()
            fig.savefig(img_path)
            plt.close(fig)
            chart_infos.append({
                "title": title,
                "type": chart_type,
                "columns": cols,
                "img_path": img_path,
                "rationale": chart.get('rationale', '')
            })
        except Exception:
            # Skip any problematic chart without failing the whole rendering
            try:
                plt.close(fig)
            except Exception:
                pass
            continue

    return chart_infos
