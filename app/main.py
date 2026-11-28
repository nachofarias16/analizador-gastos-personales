from datetime import date
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app import components as ui
from app import repository as repo


st.set_page_config(
    page_title="Analizador de gastos personales",
    page_icon="🔥",
    layout="wide",
)

st.markdown(
    """
    <style>
        button.step-up, button.step-down { display: none !important; }
    </style>
    """,
    unsafe_allow_html=True,
)


def style_fig(fig: go.Figure, title: str, yaxis_title: str = "") -> go.Figure:
    fig.update_layout(
        title=title,
        yaxis_title=yaxis_title,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E2E8F0"),
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(gridcolor="rgba(148,163,184,0.15)"),
        yaxis=dict(gridcolor="rgba(148,163,184,0.15)"),
    )
    return fig


def main() -> None:
    try:
        usuarios_df = repo.get_usuarios()
    except Exception as exc:
        st.error(f"No se pudo conectar a PostgreSQL: {exc}")
        st.stop()

    if "mostrar_onboarding" not in st.session_state:
        st.session_state["mostrar_onboarding"] = True
    if "ob_step" not in st.session_state:
        st.session_state["ob_step"] = 1
    if "usuario_id" not in st.session_state and not usuarios_df.empty:
        st.session_state["usuario_id"] = int(usuarios_df.iloc[0]["id"])

    if st.session_state["mostrar_onboarding"]:
        st.markdown(
            """
            <style>
                [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
                .stApp {
                    background: radial-gradient(circle at 50% 20%, #1E293B 0%, #0F172A 65%, #090F1D 100%) !important;
                }
            </style>
            """,
            unsafe_allow_html=True,
        )
        ui.render_onboarding_dialog(usuarios_df, repo)
        return

    if usuarios_df.empty:
        st.session_state["mostrar_onboarding"] = True
        st.rerun()

    usuario_map = {int(r["id"]): r for _, r in usuarios_df.iterrows()}
    if st.session_state.get("usuario_id") not in usuario_map:
        st.session_state["usuario_id"] = int(usuarios_df.iloc[0]["id"])

    with st.sidebar:
        st.header("Tu perfil")
        ids_lista = list(usuario_map.keys())
        uid_actual = st.session_state["usuario_id"]
        usuario_id = st.selectbox(
            "Perfil activo",
            options=ids_lista,
            index=ids_lista.index(uid_actual),
            format_func=lambda uid: str(usuario_map[uid]["nombre"]),
        )
        st.session_state["usuario_id"] = usuario_id
        usuario_row = usuario_map[usuario_id]
        usuario_nombre = str(usuario_row["nombre"])
        hormiga_guardada = float(usuario_row["hormiga_pct_tope"])
        horas_sem_guardadas = float(usuario_row["horas_semanales"])

        if st.button("Iniciar sesión / crear perfil", use_container_width=True):
            st.session_state["ob_step"] = 1
            st.session_state["mostrar_onboarding"] = True
            st.rerun()

        st.divider()
        st.subheader("Período y filtros")
        min_f, max_f = repo.get_rango_fechas_usuario(usuario_id)
        fecha_desde = st.date_input("Desde", value=min_f, min_value=date(2020, 1, 1), max_value=max_f)
        fecha_hasta = st.date_input("Hasta", value=max_f, min_value=fecha_desde, max_value=date(2030, 12, 31))

        categorias_df = repo.get_categorias(solo_activas=False)
        todas_cats = list(categorias_df["nombre"])
        cats_seleccionadas = st.multiselect(
            "Filtrar rubros (horas y compras inusuales)",
            options=todas_cats,
            default=todas_cats,
        )

        st.divider()
        st.subheader("Sensibilidad de alertas")
        nivel_anom = st.select_slider(
            "Compras fuera de lo común",
            options=["Relajada", "Normal", "Estricta"],
            value="Normal",
        )
        umbral_z = {"Relajada": 2.5, "Normal": 2.0, "Estricta": 1.5}[nivel_anom]
        hormiga_freq = st.slider("Compras mínimas al mes (gasto hormiga)", 2, 10, 4, 1)

    st.title(f"Hola, {usuario_nombre}")
    st.caption("Resumen simple de tus gastos en pesos, tu tiempo de trabajo y tus hábitos de consumo.")

    meses_disp = repo.get_meses_disponibles(usuario_id)
    mes_actual = meses_disp[0] if meses_disp else date.today().replace(day=1)
    ingreso_ref = repo.get_ultimo_ingreso_mensual(usuario_id)
    cats_activas = repo.get_categorias(solo_activas=True)
    mps_activos = repo.get_medios_pago(solo_activos=True)

    tab_resumen, tab_habitos, tab_horas, tab_gestion = st.tabs(
        ["Tu mes hoy", "Gasto hormiga y hábitos", "Horas de trabajo y alertas", "Cargar movimientos"]
    )

    with tab_resumen:
        real_df = repo.get_gasto_real_vs_nominal(usuario_id, fecha_desde, fecha_hasta)
        fijos_df = repo.get_fijos_vs_variables(usuario_id, fecha_desde, fecha_hasta)
        proy_df = repo.get_proyeccion_fin_de_mes(usuario_id, mes_actual)
        rachas_df = repo.get_rachas(usuario_id, fecha_desde, fecha_hasta)
        presup_df = repo.get_alertas_presupuesto(usuario_id, mes_actual)
        horas_ref_df = repo.get_costo_horas_trabajo(usuario_id, fecha_desde, fecha_hasta)

        if real_df.empty and horas_ref_df.empty:
            vh_ini = ingreso_ref / (horas_sem_guardadas * 4.33) if ingreso_ref > 0 else 0
            st.info(
                f"Tu perfil ya está listo. Con tu ingreso de **{ui.fmt_ars(ingreso_ref)}** "
                f"tu hora de trabajo vale **{ui.fmt_ars(vh_ini)}**. Cargá tu primer gasto abajo "
                f"(o subí un CSV en la pestaña *Cargar movimientos*) para ver tus estadísticas."
            )
            with st.container(border=True):
                st.markdown("#### Cargá tu primer gasto")
                with st.form("form_primer_gasto", clear_on_submit=True):
                    fg1, fg2 = st.columns(2)
                    fg_fecha = fg1.date_input("Fecha", value=date.today())
                    fg_monto_txt = fg2.text_input("Monto (ARS)", placeholder="Ej. 15.000")
                    fg_cat_map = {r["nombre"]: int(r["id"]) for _, r in cats_activas.iterrows()}
                    fg_mp_map = {r["nombre"]: int(r["id"]) for _, r in mps_activos.iterrows()}
                    fg_cat = fg1.selectbox("Rubro", list(fg_cat_map.keys()))
                    fg_mp = fg2.selectbox("Medio de pago", list(fg_mp_map.keys()))
                    fg_desc = st.text_input("Detalle (opcional)", placeholder="Ej. Alquiler, supermercado o café")
                    if st.form_submit_button("Guardar primer gasto", type="primary"):
                        fg_monto = ui.parse_monto_libre(fg_monto_txt)
                        if fg_monto is None:
                            st.error("Ingresá un monto válido mayor a 0.")
                        else:
                            repo.insert_gasto(usuario_id, fg_cat_map[fg_cat], fg_mp_map[fg_mp], fg_monto, fg_fecha, fg_desc)
                            st.success("Gasto guardado.")
                            st.rerun()
        else:
            ui.render_section_header(
                "Tu racha sin gastos prescindibles",
                "¿Cómo funciona el fueguito?",
                "Cuenta cuántos días seguidos pasaste sin comprar en rubros prescindibles "
                "(como delivery, café al paso, kiosco o salidas).\n\n"
                "- **0 días:** llama apagada\n"
                "- **1 a 2 días:** chispa ámbar\n"
                "- **3 a 6 días:** llama naranja\n"
                "- **1 semana (7–13 días):** llama roja\n"
                "- **2 semanas (14–29 días):** llama violeta\n"
                "- **1 mes o más (30+ días):** llama azul",
            )
            if not rachas_df.empty:
                r = rachas_df.iloc[0]
                ui.render_streak_card(
                    racha_actual=int(r["racha_actual_dias"]),
                    mejor_racha=int(r["mejor_racha_dias"]),
                    inicio_mejor=r["inicio_mejor_racha"],
                    fin_mejor=r["fin_mejor_racha"],
                    ultimo_prescindible=r["ultimo_gasto_prescindible"],
                )
            else:
                ui.render_streak_card(0, 0)

            col1, col2, col3, col4 = st.columns(4)
            if not real_df.empty:
                ultimo = real_df.iloc[-1]
                delta_real = (
                    f"{ultimo['variacion_real_pct']:+.1f}% vs mes anterior (sin inflación)"
                    if pd.notna(ultimo["variacion_real_pct"])
                    else None
                )
                col1.metric("Gastado el último mes", ui.fmt_ars(ultimo["gasto_nominal"]), delta_real)
            else:
                col1.metric("Gastado el último mes", "-")

            if not horas_ref_df.empty and pd.notna(horas_ref_df.iloc[0]["valor_hora_aplicado"]):
                vh = float(horas_ref_df.iloc[0]["valor_hora_aplicado"])
                col2.metric("Valor de tu hora", ui.fmt_ars(vh))
            elif ingreso_ref > 0:
                col2.metric("Valor de tu hora (est.)", ui.fmt_ars(ingreso_ref / (horas_sem_guardadas * 4.33)))
            else:
                col2.metric("Valor de tu hora", "-")

            if not fijos_df.empty and pd.notna(fijos_df.iloc[-1]["pct_fijos_ingreso"]):
                ult_f = fijos_df.iloc[-1]
                col3.metric(
                    "Comprometido en fijos",
                    f"{ult_f['pct_fijos_ingreso']:.0f}% del sueldo",
                    ui.fmt_ars(ult_f["gasto_fijo"]),
                )
            else:
                col3.metric("Comprometido en fijos", "-")

            if not proy_df.empty:
                p = proy_df.iloc[0]
                col4.metric(
                    f"Cierre estimado ({pd.to_datetime(p['mes']).strftime('%m/%Y')})",
                    ui.fmt_ars(p["gasto_total_proyectado"]),
                    f"Saldo: {ui.fmt_ars(p['saldo_proyectado'])}",
                )
            else:
                col4.metric("Cierre estimado", "-")

            if not proy_df.empty:
                p = proy_df.iloc[0]
                alerta = p["estado_alerta"]
                nota_est = (
                    " (usando tu sueldo del mes anterior porque todavía no cargaste el de este mes)"
                    if p["ingreso_es_estimado"]
                    else ""
                )
                resumen_proy = (
                    f"Al día {int(p['dias_transcurridos'])} de {int(p['dias_del_mes'])}, "
                    f"venís gastando {ui.fmt_ars(p['ritmo_diario_variable'])} por día en variables. "
                    f"Sumando tus fijos ({ui.fmt_ars(p['fijos_proyectados'])}), cerrarías el mes en "
                    f"**{ui.fmt_ars(p['gasto_total_proyectado'])}** frente a un ingreso de "
                    f"**{ui.fmt_ars(p['ingreso_referencia'])}**{nota_est}."
                )
                if alerta == "DEFICIT_PROYECTADO":
                    st.error(f"A este ritmo no llegás a cubrir el mes ({ui.fmt_ars(p['saldo_proyectado'])}). {resumen_proy}")
                elif alerta == "MARGEN_AJUSTADO":
                    st.warning(f"Venís con poco margen para fin de mes ({ui.fmt_ars(p['saldo_proyectado'])}). {resumen_proy}")
                elif alerta == "OK":
                    st.success(f"Venís bien encaminado: te quedarían {ui.fmt_ars(p['saldo_proyectado'])} al cierre. {resumen_proy}")
                else:
                    st.info("Cargá tu ingreso del mes en 'Cargar movimientos' para proyectar si llegás a fin de mes.")

            c_izq, c_der = st.columns(2)
            with c_izq:
                ui.render_section_header(
                    "¿Gastaste más o solo subieron los precios?",
                    "Gasto real vs. gasto en pesos del momento",
                    "Con inflación, gastar más pesos no siempre significa consumir más. "
                    "La línea azul trae todos tus meses a **pesos de hoy** usando el IPC: "
                    "si sube, realmente consumiste más; si baja, gastaste más pesos solo por los precios.",
                )
                if not real_df.empty:
                    real_df["mes_label"] = pd.to_datetime(real_df["mes"]).dt.strftime("%Y-%m")
                    mes_base_str = pd.to_datetime(real_df["mes_base"].iloc[0]).strftime("%m/%Y")
                    fig_ipc = go.Figure()
                    fig_ipc.add_trace(
                        go.Scatter(
                            x=real_df["mes_label"],
                            y=real_df["gasto_nominal"],
                            mode="lines+markers",
                            name="Lo que pagaste ese mes",
                            line=dict(color="#94A3B8", width=2, dash="dash"),
                        )
                    )
                    fig_ipc.add_trace(
                        go.Scatter(
                            x=real_df["mes_label"],
                            y=real_df["gasto_real"],
                            mode="lines+markers",
                            name=f"A precios de {mes_base_str}",
                            line=dict(color="#3B82F6", width=3),
                        )
                    )
                    st.plotly_chart(style_fig(fig_ipc, "", "ARS"), use_container_width=True)
                else:
                    st.info("Todavía no hay gastos con datos de inflación en este período.")

            with c_der:
                ui.render_section_header(
                    "¿Cuánto se va en fijos y cuánto te queda libre?",
                    "Gastos fijos vs. variables",
                    "Los **gastos fijos** (alquiler, expensas, internet) ya están comprometidos antes de empezar el mes. "
                    "Compararlos contra la línea verde (tu ingreso) te muestra cuánto margen real tenés para el resto.",
                )
                if not fijos_df.empty:
                    fijos_df["mes_label"] = pd.to_datetime(fijos_df["mes"]).dt.strftime("%Y-%m")
                    fig_fv = go.Figure()
                    fig_fv.add_trace(
                        go.Bar(name="Gastos fijos", x=fijos_df["mes_label"], y=fijos_df["gasto_fijo"], marker_color="#1D4ED8")
                    )
                    fig_fv.add_trace(
                        go.Bar(name="Gastos variables", x=fijos_df["mes_label"], y=fijos_df["gasto_variable"], marker_color="#38BDF8")
                    )
                    fig_fv.add_trace(
                        go.Scatter(
                            name="Tu ingreso",
                            x=fijos_df["mes_label"],
                            y=fijos_df["ingreso_total"],
                            mode="lines+markers",
                            line=dict(color="#22C55E", width=3),
                        )
                    )
                    fig_fv.update_layout(barmode="stack")
                    st.plotly_chart(style_fig(fig_fv, "", "ARS"), use_container_width=True)
                else:
                    st.info("Cargá tus primeros ingresos y gastos para ver esta comparación.")

            ui.render_section_header(
                f"Tus límites del mes ({pd.to_datetime(mes_actual).strftime('%m/%Y')})",
                "Control de presupuestos",
                "Definí un tope mensual para cada rubro y te avisamos en amarillo cuando superás el **80%** "
                "y en rojo cuando pasás el **100%**.",
            )
            if not presup_df.empty:
                for _, row in presup_df.iterrows():
                    pct = float(row["pct_consumido"])
                    estado = row["estado_alerta"]
                    icono = "🔴" if estado == "EXCEDIDO" else ("🟡" if estado == "PROXIMO_AL_LIMITE" else "🟢")
                    restante = float(row["monto_restante"])
                    texto_estado = (
                        f"Te pasaste por {ui.fmt_ars(abs(restante))}"
                        if restante < 0
                        else f"Te quedan {ui.fmt_ars(restante)}"
                    )
                    p_col1, p_col2 = st.columns([3, 1])
                    with p_col1:
                        st.write(
                            f"{icono} **{row['categoria']}** — {ui.fmt_ars(row['monto_gastado'])} de {ui.fmt_ars(row['monto_tope'])} ({pct:.0f}%)"
                        )
                        st.progress(min(pct / 100.0, 1.0))
                    with p_col2:
                        st.caption(texto_estado)
            else:
                st.info("Todavía no definiste límites mensuales. Podés cargarlos en 'Cargar movimientos'.")

    with tab_habitos:
        ui.render_section_header(
            "¿Hasta qué monto considerás un gasto hormiga?",
            "¿Qué es el gasto hormiga y por qué conviene frenarlo?",
            "Son compras prescindibles de monto bajo que se repiten varias veces al mes "
            "(café al paso, kiosco, delivery). Como cada una parece barata, pasan desapercibidas, "
            "pero al año pueden sumar el equivalente a uno o varios sueldos.\n\n"
            "Mové el control para ajustar cuánto dinero por compra considerás gasto hormiga.",
            etiqueta_ayuda="¿Qué es un gasto hormiga?",
        )

        val_col, ctrl_col = st.columns([0.42, 0.58], vertical_alignment="center")
        with ctrl_col:
            hormiga_pct_ui = st.slider(
                "Ajustá el límite (% de tu sueldo)",
                min_value=0.5,
                max_value=5.0,
                value=float(min(max(hormiga_guardada, 0.5), 5.0)),
                step=0.25,
                format="%.2f%%",
                key=f"slider_hormiga_{usuario_id}",
            )
            if st.button("Guardar este límite en mi perfil"):
                repo.update_preferencias_usuario(usuario_id, horas_sem_guardadas, hormiga_pct_ui)
                st.success("Límite guardado.")
                st.rerun()

        with val_col:
            if ingreso_ref > 0:
                ui.render_hormiga_valor_card(ingreso_ref * (hormiga_pct_ui / 100.0), hormiga_pct_ui)
            else:
                st.info("Cargá tu ingreso mensual para ver el límite en pesos.")

        hormiga_df = repo.get_gasto_hormiga(
            usuario_id, fecha_desde, fecha_hasta, hormiga_pct_ui / 100.0, hormiga_freq
        )
        if not hormiga_df.empty:
            total_periodo_h = float(hormiga_df["acumulado_mensual"].sum())
            ultimo_mes_h = hormiga_df["mes"].max()
            mes_reciente_h = float(hormiga_df[hormiga_df["mes"] == ultimo_mes_h]["acumulado_mensual"].sum())
            anual_est_h = mes_reciente_h * 12

            hc1, hc2, hc3 = st.columns(3)
            hc1.metric("Hormiga del último mes", ui.fmt_ars(mes_reciente_h))
            hc2.metric("Si seguís así 1 año", ui.fmt_ars(anual_est_h))
            hc3.metric("Total del período", ui.fmt_ars(total_periodo_h))

            hormiga_df["mes_label"] = pd.to_datetime(hormiga_df["mes"]).dt.strftime("%Y-%m")
            fig_h = px.bar(
                hormiga_df,
                x="mes_label",
                y="acumulado_mensual",
                color="categoria",
                barmode="group",
                labels={"mes_label": "Mes", "acumulado_mensual": "Acumulado mensual (ARS)", "categoria": "Rubro"},
            )
            st.plotly_chart(style_fig(fig_h, "Cuánto sumaron tus gastos hormiga cada mes", "ARS"), use_container_width=True)

            tabla_h = hormiga_df[
                ["mes_label", "categoria", "cantidad_compras", "ticket_promedio", "acumulado_mensual", "pct_ingreso_mensual", "proyeccion_anual"]
            ].rename(
                columns={
                    "mes_label": "Mes",
                    "categoria": "Rubro",
                    "cantidad_compras": "Compras",
                    "ticket_promedio": "Promedio por compra",
                    "acumulado_mensual": "Total del mes",
                    "pct_ingreso_mensual": "% de tu sueldo",
                    "proyeccion_anual": "Proyección en 1 año",
                }
            )
            st.dataframe(tabla_h, use_container_width=True, hide_index=True)
        else:
            st.success("No se detectaron gastos hormiga con este límite.")

        st.divider()
        est_df = repo.get_estacionalidad(usuario_id, fecha_desde, fecha_hasta)
        c1, c2 = st.columns(2)
        with c1:
            ui.render_section_header(
                "¿Qué días de la semana gastás más?",
                "Patrón semanal",
                "Muestra tu promedio de gasto variable en cada día de la semana para identificar "
                "si tus gastos se disparan los fines de semana o ciertos días puntuales.",
            )
            dow_df = est_df[est_df["dimension"] == "dia_semana"] if not est_df.empty else pd.DataFrame()
            if not dow_df.empty:
                fig_dow = px.bar(
                    dow_df,
                    x="etiqueta",
                    y="gasto_promedio_diario",
                    color="gasto_promedio_diario",
                    color_continuous_scale="Blues",
                    labels={"etiqueta": "", "gasto_promedio_diario": "Promedio diario (ARS)"},
                )
                fig_dow.update_coloraxes(showscale=False)
                st.plotly_chart(style_fig(fig_dow, "", "ARS"), use_container_width=True)
            else:
                st.info("Sin gastos variables suficientes para analizar por día.")

        with c2:
            ui.render_section_header(
                "¿Cuándo gastás más en el mes?",
                "Efecto día de cobro",
                "Compara cuánto gastás por día durante los primeros 7 días después de cobrar "
                "frente a la última semana del mes.",
            )
            mom_df = est_df[est_df["dimension"] == "momento_mes"] if not est_df.empty else pd.DataFrame()
            if not mom_df.empty:
                fig_mom = px.bar(
                    mom_df,
                    x="etiqueta",
                    y="gasto_promedio_diario",
                    text_auto=".0f",
                    color="etiqueta",
                    color_discrete_sequence=["#EF4444", "#3B82F6", "#10B981"],
                    labels={"etiqueta": "", "gasto_promedio_diario": "Promedio diario (ARS)"},
                )
                fig_mom.update_layout(showlegend=False)
                st.plotly_chart(style_fig(fig_mom, "", "ARS"), use_container_width=True)
            else:
                st.info("Sin datos suficientes para comparar momentos del mes.")

    with tab_horas:
        horas_df = repo.get_costo_horas_trabajo(usuario_id, fecha_desde, fecha_hasta)
        anom_df = repo.get_gastos_anomalos(usuario_id, fecha_desde, fecha_hasta, umbral_z)

        if not horas_df.empty and cats_seleccionadas:
            horas_df = horas_df[horas_df["categoria"].isin(cats_seleccionadas)]
        if not anom_df.empty and cats_seleccionadas:
            anom_df = anom_df[anom_df["categoria"].isin(cats_seleccionadas)]

        ui.render_section_header(
            "¿Cuántas horas de tu trabajo costó cada gasto?",
            "El precio real en tiempo de vida",
            "Dividimos tu ingreso mensual por las horas que trabajaste para saber cuánto vale tu hora. "
            "Ver que una compra equivale a 5 horas de trabajo ayuda mucho más a decidir que mirar solo el monto en pesos.",
        )

        if not horas_df.empty:
            if horas_df["es_estimado"].any():
                mes_ref = pd.to_datetime(
                    horas_df[horas_df["es_estimado"]]["mes_ingreso_referencia"].iloc[0]
                ).strftime("%m/%Y")
                vh_ref = float(horas_df[horas_df["es_estimado"]]["valor_hora_aplicado"].iloc[0])
                st.info(
                    f"Todavía no cargaste tu sueldo del último mes, así que estimamos estas horas usando "
                    f"el valor de tu hora de {mes_ref} ({ui.fmt_ars(vh_ref)}/h)."
                )

            total_horas = float(horas_df["horas_trabajo"].dropna().sum())
            por_cat = (
                horas_df.groupby("categoria", as_index=False)["horas_trabajo"]
                .sum()
                .sort_values("horas_trabajo", ascending=True)
            )
            top_cat = por_cat.iloc[-1] if not por_cat.empty else None

            k1, k2, k3 = st.columns(3)
            k1.metric("Tiempo trabajado en gastos", ui.fmt_horas(total_horas))
            k2.metric("Equivalente en jornadas (8 h)", f"{total_horas / 8.0:.1f} días")
            if top_cat is not None:
                k3.metric("Rubro que más tiempo te lleva", str(top_cat["categoria"]), ui.fmt_horas(top_cat["horas_trabajo"]))

            fig_hrs = px.bar(
                por_cat,
                x="horas_trabajo",
                y="categoria",
                orientation="h",
                color="horas_trabajo",
                color_continuous_scale="Teal",
                labels={"horas_trabajo": "Horas de trabajo", "categoria": ""},
            )
            fig_hrs.update_coloraxes(showscale=False)
            st.plotly_chart(style_fig(fig_hrs, "Horas de trabajo destinadas a cada rubro", ""), use_container_width=True)

            tabla_horas = horas_df.copy()
            tabla_horas["Tiempo de trabajo"] = tabla_horas["horas_trabajo"].apply(ui.fmt_horas)
            tabla_horas["Monto"] = tabla_horas["monto"].apply(ui.fmt_ars)
            tabla_horas["Referencia"] = tabla_horas["es_estimado"].apply(
                lambda x: "Estimado (mes anterior)" if x else "Sueldo del mes"
            )
            st.dataframe(
                tabla_horas[["fecha", "categoria", "descripcion", "Monto", "Tiempo de trabajo", "Referencia"]].rename(
                    columns={"fecha": "Fecha", "categoria": "Rubro", "descripcion": "Detalle"}
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No hay gastos para mostrar con los filtros elegidos.")

        st.divider()
        ui.render_section_header(
            "Compras fuera de lo común",
            "¿Cómo detectamos gastos inusuales?",
            "Comparamos cada compra contra tu promedio histórico dentro del mismo rubro. "
            "Cuando una compra se aleja mucho de lo que solés gastar ahí, aparece destacada "
            "para que revises si fue un gasto extraordinario o un error de carga.",
        )
        if not anom_df.empty:
            for _, row in anom_df.iterrows():
                veces = float(row["monto"]) / float(row["promedio_categoria"]) if row["promedio_categoria"] else 0
                st.warning(
                    f"**{row['fecha']} · {row['categoria']}** — {row['descripcion'] or 'Sin detalle'}: "
                    f"gastaste **{ui.fmt_ars(row['monto'])}** "
                    f"({veces:.1f}x tu promedio habitual de {ui.fmt_ars(row['promedio_categoria'])} en este rubro)."
                )
        else:
            st.success("No aparecieron compras fuera de lo común con la sensibilidad elegida.")

    with tab_gestion:
        sub_gasto, sub_ingreso, sub_csv, sub_catalogos = st.tabs(
            ["Nuevo gasto", "Nuevo ingreso", "Importar CSV", "Rubros, inflación (IPC) y límites"]
        )

        with sub_gasto:
            with st.form("form_nuevo_gasto", clear_on_submit=True):
                g_c1, g_c2 = st.columns(2)
                g_fecha = g_c1.date_input("Fecha", value=date.today())
                g_monto_txt = g_c2.text_input("Monto (ARS)", placeholder="Ej. 15.000")
                g_cat_map = {r["nombre"]: int(r["id"]) for _, r in cats_activas.iterrows()}
                g_mp_map = {r["nombre"]: int(r["id"]) for _, r in mps_activos.iterrows()}
                g_cat = g_c1.selectbox("Rubro", list(g_cat_map.keys()))
                g_mp = g_c2.selectbox("Medio de pago", list(g_mp_map.keys()))
                g_desc = st.text_input("Detalle (opcional)", placeholder="Ej. Supermercado de la semana")
                if st.form_submit_button("Guardar gasto", type="primary"):
                    g_monto = ui.parse_monto_libre(g_monto_txt)
                    if g_monto is None:
                        st.error("Ingresá un monto válido mayor a 0.")
                    else:
                        repo.insert_gasto(usuario_id, g_cat_map[g_cat], g_mp_map[g_mp], g_monto, g_fecha, g_desc)
                        st.success("Gasto guardado.")
                        st.rerun()

        with sub_ingreso:
            with st.form("form_nuevo_ingreso", clear_on_submit=True):
                i_c1, i_c2, i_c3 = st.columns(3)
                i_fecha = i_c1.date_input("Fecha de cobro", value=date.today())
                i_monto_txt = i_c2.text_input("Monto neto (ARS)", placeholder="Ej. 1.500.000")
                i_horas_txt = i_c3.text_input(
                    "Horas trabajadas en el mes",
                    placeholder=f"Ej. {round(horas_sem_guardadas * 4.33):.0f}",
                )
                i_desc = st.text_input("Detalle (opcional)", placeholder="Ej. Sueldo mensual")
                if st.form_submit_button("Guardar ingreso", type="primary"):
                    i_monto = ui.parse_monto_libre(i_monto_txt)
                    i_horas = ui.parse_monto_libre(i_horas_txt)
                    if i_monto is None:
                        st.error("Ingresá un monto válido mayor a 0.")
                    elif i_horas is None or i_horas > 744:
                        st.error("Ingresá una cantidad de horas válida (entre 1 y 744).")
                    else:
                        repo.insert_ingreso(usuario_id, i_monto, i_fecha, i_horas, i_desc)
                        st.success("Ingreso guardado.")
                        st.rerun()

        with sub_csv:
            st.write("Subí un archivo CSV con las columnas: `fecha, categoria, medio_pago, monto, descripcion` (opcional).")
            archivo = st.file_uploader("Elegir archivo CSV", type=["csv"])
            if archivo is not None:
                df_preview = pd.read_csv(archivo)
                st.dataframe(df_preview.head(10), use_container_width=True, hide_index=True)
                if st.button("Importar gastos", type="primary"):
                    insertados, errores = repo.importar_gastos_csv(usuario_id, df_preview)
                    if insertados > 0:
                        st.success(f"Se importaron {insertados} gastos para {usuario_nombre}.")
                    if errores:
                        st.warning(f"{len(errores)} filas rechazadas:\n" + "\n".join(f"- {e}" for e in errores))
                    if insertados > 0 and not errores:
                        st.rerun()

        with sub_catalogos:
            cat_col, ipc_col, pre_col = st.columns(3)

            with cat_col:
                st.markdown("#### Rubros")
                with st.form("form_nueva_cat", clear_on_submit=True):
                    c_nom = st.text_input("Nombre del rubro", placeholder="Ej. Mascotas")
                    c_tipo = st.selectbox("Tipo", ["variable", "fijo"])
                    c_presc = st.checkbox("Es prescindible (cuenta para la racha)", value=True)
                    if st.form_submit_button("Crear rubro"):
                        try:
                            repo.create_categoria(c_nom, c_tipo, c_presc)
                            st.success("Rubro creado.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"No se pudo crear: {exc}")

                todas_df = repo.get_categorias(solo_activas=False)
                cat_toggle_map = {
                    f"{r['nombre']} ({'Activo' if r['activa'] else 'Inactivo'})": (int(r["id"]), bool(r["activa"]))
                    for _, r in todas_df.iterrows()
                }
                cat_sel = st.selectbox("Activar o desactivar rubro", list(cat_toggle_map.keys()))
                if st.button("Cambiar estado"):
                    cid, activa_actual = cat_toggle_map[cat_sel]
                    repo.toggle_categoria(cid, not activa_actual)
                    st.rerun()

            with ipc_col:
                st.markdown("#### Inflación mensual (IPC)")
                with st.form("form_ipc", clear_on_submit=True):
                    ipc_mes = st.date_input("Mes", value=date.today().replace(day=1))
                    ipc_ind_txt = st.text_input("Índice nivel general", placeholder="Ej. 9500.0000")
                    ipc_fuente = st.text_input("Fuente", value="INDEC")
                    if st.form_submit_button("Guardar IPC"):
                        ipc_ind = ui.parse_monto_libre(ipc_ind_txt)
                        if ipc_ind is None:
                            st.error("Ingresá un valor de índice válido.")
                        else:
                            repo.upsert_ipc(ipc_mes, ipc_ind, ipc_fuente)
                            st.success("IPC actualizado.")
                            st.rerun()
                st.dataframe(
                    repo.get_ipc_mensual().rename(
                        columns={"mes": "Mes", "indice": "Índice", "variacion_mensual_pct": "Variación %", "fuente": "Fuente"}
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

            with pre_col:
                st.markdown("#### Límites mensuales")
                with st.form("form_presup", clear_on_submit=True):
                    pr_cat_map = {r["nombre"]: int(r["id"]) for _, r in cats_activas.iterrows()}
                    pr_cat = st.selectbox("Rubro", list(pr_cat_map.keys()))
                    pr_mes = st.date_input("Mes", value=mes_actual)
                    pr_tope_txt = st.text_input("Tope mensual (ARS)", placeholder="Ej. 150.000")
                    if st.form_submit_button("Guardar límite"):
                        pr_tope = ui.parse_monto_libre(pr_tope_txt)
                        if pr_tope is None:
                            st.error("Ingresá un monto tope válido.")
                        else:
                            repo.upsert_presupuesto(usuario_id, pr_cat_map[pr_cat], pr_mes, pr_tope)
                            st.success("Límite guardado.")
                            st.rerun()


if __name__ == "__main__":
    main()
