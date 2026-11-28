import pandas as pd
import plotly.graph_objects as go

from app.components import fmt_ars


PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}


def _apply_editorial_layout(
    fig: go.Figure,
    yaxis_prefix: str = "$ ",
    yaxis_suffix: str = "",
    height: int = 300,
    show_legend: bool = True,
    horizontal: bool = False,
) -> go.Figure:
    grid_color = "rgba(255, 255, 255, 0.06)"
    axis_font = dict(family="JetBrains Mono, monospace", color="#8E95A0", size=11)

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
        font=dict(family="Plus Jakarta Sans, system-ui, sans-serif", color="#E5E7EB", size=12),
        margin=dict(l=4, r=8, t=26, b=4),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=11, color="#A1A8B3"),
            bgcolor="rgba(0,0,0,0)",
        ),
        hovermode="y unified" if horizontal else "x unified",
        hoverlabel=dict(
            bgcolor="#181B1F",
            bordercolor="#2F353D",
            font=dict(family="JetBrains Mono, monospace", color="#F4F4F0", size=11),
        ),
        bargap=0.38,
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
            name=f"Real (pesos {mes_base_str})",
            line=dict(color="#10B981", width=2.6, shape="spline", smoothing=0.5),
            marker=dict(size=6, color="#10B981", line=dict(color="#111315", width=2)),
            fill="tozeroy",
            fillcolor="rgba(16, 185, 129, 0.08)",
            hovertemplate="Real: $ %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["mes_label"],
            y=df["gasto_nominal"],
            mode="lines+markers",
            name="Nominal",
            line=dict(color="#717985", width=1.8, dash="dot", shape="spline", smoothing=0.5),
            marker=dict(size=5, color="#8E95A0"),
            hovertemplate="Nominal: $ %{y:,.0f}<extra></extra>",
        )
    )
    return _apply_editorial_layout(fig, height=295)


def chart_fijos_vs_variables(fijos_df: pd.DataFrame) -> go.Figure:
    df = fijos_df.copy()
    df["mes_label"] = pd.to_datetime(df["mes"]).dt.strftime("%b %y")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Fijos",
            x=df["mes_label"],
            y=df["gasto_fijo"],
            marker=dict(color="#323942", cornerradius=4),
            hovertemplate="Fijos: $ %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Variables",
            x=df["mes_label"],
            y=df["gasto_variable"],
            marker=dict(color="#10B981", cornerradius=4),
            hovertemplate="Variables: $ %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            name="Ingreso",
            x=df["mes_label"],
            y=df["ingreso_total"],
            mode="lines+markers",
            line=dict(color="#F4F4F0", width=2.2, shape="spline", smoothing=0.4),
            marker=dict(size=6, color="#F4F4F0", line=dict(color="#111315", width=2)),
            hovertemplate="Ingreso: $ %{y:,.0f}<extra></extra>",
        )
    )
    fig.update_layout(barmode="stack")
    return _apply_editorial_layout(fig, height=295)


def chart_gasto_hormiga(hormiga_df: pd.DataFrame) -> go.Figure:
    df = hormiga_df.copy()
    df["mes_label"] = pd.to_datetime(df["mes"]).dt.strftime("%b %y")
    paleta = ["#F59E0B", "#E11D48", "#10B981", "#94A3B8", "#38BDF8"]

    fig = go.Figure()
    for idx, cat in enumerate(df["categoria"].unique()):
        sub = df[df["categoria"] == cat]
        fig.add_trace(
            go.Bar(
                name=str(cat),
                x=sub["mes_label"],
                y=sub["acumulado_mensual"],
                marker=dict(color=paleta[idx % len(paleta)], cornerradius=4),
                hovertemplate=f"{cat}: $ %{{y:,.0f}}<extra></extra>",
            )
        )
    fig.update_layout(barmode="group")
    return _apply_editorial_layout(fig, height=280)


def chart_dia_semana(dow_df: pd.DataFrame) -> go.Figure:
    max_val = float(dow_df["gasto_promedio_diario"].max()) if not dow_df.empty else 1.0
    colores = [
        "#10B981" if float(v) >= max_val * 0.85 else "#282E36"
        for v in dow_df["gasto_promedio_diario"]
    ]
    etiquetas_cortas = [str(e)[:3] for e in dow_df["etiqueta"]]

    fig = go.Figure(
        go.Bar(
            x=etiquetas_cortas,
            y=dow_df["gasto_promedio_diario"],
            customdata=dow_df["etiqueta"],
            marker=dict(color=colores, cornerradius=4),
            hovertemplate="%{customdata}: $ %{y:,.0f}/día<extra></extra>",
        )
    )
    return _apply_editorial_layout(fig, height=260, show_legend=False)


def chart_momento_mes(mom_df: pd.DataFrame) -> go.Figure:
    colores = ["#F59E0B", "#323942", "#10B981"]
    fig = go.Figure(
        go.Bar(
            x=mom_df["etiqueta"],
            y=mom_df["gasto_promedio_diario"],
            text=[fmt_ars(v) for v in mom_df["gasto_promedio_diario"]],
            textposition="outside",
            textfont=dict(family="JetBrains Mono, monospace", color="#D1D5DB", size=11),
            marker=dict(color=colores[: len(mom_df)], cornerradius=5),
            hovertemplate="%{x}: $ %{y:,.0f}/día<extra></extra>",
        )
    )
    max_y = float(mom_df["gasto_promedio_diario"].max()) * 1.24 if not mom_df.empty else 1
    fig.update_yaxes(range=[0, max_y])
    return _apply_editorial_layout(fig, height=260, show_legend=False)


def chart_horas_por_rubro(por_cat_df: pd.DataFrame) -> go.Figure:
    df = por_cat_df.sort_values("horas_trabajo", ascending=True)
    max_val = float(df["horas_trabajo"].max()) if not df.empty else 1.0
    colores = [
        "#10B981" if float(v) >= max_val * 0.7 else "#2D343D"
        for v in df["horas_trabajo"]
    ]
    fig = go.Figure(
        go.Bar(
            x=df["horas_trabajo"],
            y=df["categoria"],
            orientation="h",
            text=[f"{v:.1f} h" for v in df["horas_trabajo"]],
            textposition="outside",
            textfont=dict(family="JetBrains Mono, monospace", color="#A1A8B3", size=11),
            marker=dict(color=colores, cornerradius=4),
            hovertemplate="%{y}: %{x:.1f} horas<extra></extra>",
        )
    )
    fig.update_xaxes(range=[0, max_val * 1.2])
    return _apply_editorial_layout(
        fig,
        yaxis_prefix="",
        yaxis_suffix=" h",
        height=max(250, len(df) * 32 + 56),
        show_legend=False,
        horizontal=True,
    )
