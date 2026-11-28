import pandas as pd
import plotly.graph_objects as go

from app.components import fmt_ars


PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


def _apply_fintech_layout(
    fig: go.Figure,
    yaxis_prefix: str = "$ ",
    yaxis_suffix: str = "",
    height: int = 320,
    show_legend: bool = True,
    horizontal: bool = False,
) -> go.Figure:
    grid_color = "rgba(148, 163, 184, 0.09)"
    axis_font = dict(color="#94A3B8", size=12)

    xaxis_cfg = dict(
        showgrid=horizontal,
        gridcolor=grid_color,
        zeroline=False,
        showline=False,
        tickfont=axis_font,
    )
    yaxis_cfg = dict(
        showgrid=not horizontal,
        gridcolor=grid_color,
        zeroline=False,
        showline=False,
        tickfont=axis_font,
    )
    if not horizontal:
        yaxis_cfg["tickprefix"] = yaxis_prefix
        yaxis_cfg["ticksuffix"] = yaxis_suffix
    else:
        xaxis_cfg["tickprefix"] = yaxis_prefix
        xaxis_cfg["ticksuffix"] = yaxis_suffix

    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", color="#E2E8F0", size=13),
        margin=dict(l=8, r=8, t=28, b=8),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=12, color="#CBD5E1"),
            bgcolor="rgba(0,0,0,0)",
        ),
        hovermode="y unified" if horizontal else "x unified",
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="rgba(148,163,184,0.3)",
            font=dict(color="#F8FAFC", size=12),
        ),
        bargap=0.34,
        xaxis=xaxis_cfg,
        yaxis=yaxis_cfg,
    )
    return fig


def chart_real_vs_nominal(real_df: pd.DataFrame) -> go.Figure:
    df = real_df.copy()
    df["mes_label"] = pd.to_datetime(df["mes"]).dt.strftime("%b %y")
    mes_base_str = pd.to_datetime(df["mes_base"].iloc[0]).strftime("%m/%Y")

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["mes_label"],
            y=df["gasto_real"],
            mode="lines+markers",
            name=f"A precios de {mes_base_str}",
            line=dict(color="#6366F1", width=3, shape="spline", smoothing=0.7),
            marker=dict(size=7, color="#818CF8", line=dict(color="#0F172A", width=2)),
            fill="tozeroy",
            fillcolor="rgba(99, 102, 241, 0.14)",
            hovertemplate="<b>Real:</b> $ %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["mes_label"],
            y=df["gasto_nominal"],
            mode="lines+markers",
            name="Lo que pagaste ese mes",
            line=dict(color="#64748B", width=2, dash="dot", shape="spline", smoothing=0.7),
            marker=dict(size=6, color="#94A3B8"),
            hovertemplate="<b>Nominal:</b> $ %{y:,.0f}<extra></extra>",
        )
    )
    return _apply_fintech_layout(fig, height=310)


def chart_fijos_vs_variables(fijos_df: pd.DataFrame) -> go.Figure:
    df = fijos_df.copy()
    df["mes_label"] = pd.to_datetime(df["mes"]).dt.strftime("%b %y")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Fijos",
            x=df["mes_label"],
            y=df["gasto_fijo"],
            marker=dict(color="#4F46E5", cornerradius=6),
            hovertemplate="<b>Fijos:</b> $ %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Variables",
            x=df["mes_label"],
            y=df["gasto_variable"],
            marker=dict(color="#38BDF8", cornerradius=6),
            hovertemplate="<b>Variables:</b> $ %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            name="Ingreso",
            x=df["mes_label"],
            y=df["ingreso_total"],
            mode="lines+markers",
            line=dict(color="#34D399", width=3, shape="spline", smoothing=0.6),
            marker=dict(size=7, color="#34D399", line=dict(color="#0F172A", width=2)),
            hovertemplate="<b>Ingreso:</b> $ %{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(barmode="stack")
    return _apply_fintech_layout(fig, height=310)


def chart_gasto_hormiga(hormiga_df: pd.DataFrame) -> go.Figure:
    df = hormiga_df.copy()
    df["mes_label"] = pd.to_datetime(df["mes"]).dt.strftime("%b %y")
    paleta = ["#F472B6", "#A78BFA", "#38BDF8", "#FBBF24", "#34D399"]

    fig = go.Figure()
    for idx, cat in enumerate(df["categoria"].unique()):
        sub = df[df["categoria"] == cat]
        fig.add_trace(
            go.Bar(
                name=str(cat),
                x=sub["mes_label"],
                y=sub["acumulado_mensual"],
                marker=dict(color=paleta[idx % len(paleta)], cornerradius=8),
                hovertemplate=f"<b>{cat}:</b> $ %{{y:,.0f}}<extra></extra>",
            )
        )
    fig.update_layout(barmode="group")
    return _apply_fintech_layout(fig, height=290)


def chart_dia_semana(dow_df: pd.DataFrame) -> go.Figure:
    max_val = float(dow_df["gasto_promedio_diario"].max()) if not dow_df.empty else 1.0
    colores = [
        "#6366F1" if float(v) >= max_val * 0.85 else "rgba(99, 102, 241, 0.42)"
        for v in dow_df["gasto_promedio_diario"]
    ]
    etiquetas_cortas = [str(e)[:3] for e in dow_df["etiqueta"]]

    fig = go.Figure(
        go.Bar(
            x=etiquetas_cortas,
            y=dow_df["gasto_promedio_diario"],
            customdata=dow_df["etiqueta"],
            marker=dict(color=colores, cornerradius=8),
            hovertemplate="<b>%{customdata}:</b> $ %{y:,.0f}/día<extra></extra>",
        )
    )
    return _apply_fintech_layout(fig, height=270, show_legend=False)


def chart_momento_mes(mom_df: pd.DataFrame) -> go.Figure:
    colores = ["#FB7185", "#60A5FA", "#34D399"]
    fig = go.Figure(
        go.Bar(
            x=mom_df["etiqueta"],
            y=mom_df["gasto_promedio_diario"],
            text=[fmt_ars(v) for v in mom_df["gasto_promedio_diario"]],
            textposition="outside",
            textfont=dict(color="#E2E8F0", size=12),
            marker=dict(color=colores[: len(mom_df)], cornerradius=10),
            hovertemplate="<b>%{x}:</b> $ %{y:,.0f}/día<extra></extra>",
        )
    )
    max_y = float(mom_df["gasto_promedio_diario"].max()) * 1.22 if not mom_df.empty else 1
    fig.update_yaxes(range=[0, max_y])
    return _apply_fintech_layout(fig, height=270, show_legend=False)


def chart_horas_por_rubro(por_cat_df: pd.DataFrame) -> go.Figure:
    df = por_cat_df.sort_values("horas_trabajo", ascending=True)
    max_val = float(df["horas_trabajo"].max()) if not df.empty else 1.0
    colores = [
        "#2DD4BF" if float(v) >= max_val * 0.7 else "rgba(45, 212, 191, 0.48)"
        for v in df["horas_trabajo"]
    ]
    fig = go.Figure(
        go.Bar(
            x=df["horas_trabajo"],
            y=df["categoria"],
            orientation="h",
            text=[f"{v:.1f} h" for v in df["horas_trabajo"]],
            textposition="outside",
            textfont=dict(color="#CBD5E1", size=12),
            marker=dict(color=colores, cornerradius=8),
            hovertemplate="<b>%{y}:</b> %{x:.1f} horas de trabajo<extra></extra>",
        )
    )
    fig.update_xaxes(range=[0, max_val * 1.18])
    return _apply_fintech_layout(
        fig,
        yaxis_prefix="",
        yaxis_suffix=" h",
        height=max(260, len(df) * 34 + 60),
        show_legend=False,
        horizontal=True,
    )
