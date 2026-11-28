from datetime import date
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app import repository as repo


st.set_page_config(
    page_title="Analizador de gastos personales",
    page_icon="📊",
    layout="wide",
)


def fmt_ars(valor: float | None) -> str:
    if valor is None or pd.isna(valor):
        return "-"
    signo = "-" if valor < 0 else ""
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{signo}$ {texto}"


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
    st.title("Analizador de gastos personales")
    st.caption("Seguimiento financiero en ARS con ajuste por IPC, costo en horas de trabajo y analítica SQL en PostgreSQL.")

    try:
        usuarios_df = repo.get_usuarios()
    except Exception as exc:
        st.error(f"No se pudo conectar a PostgreSQL: {exc}")
        st.stop()

    if usuarios_df.empty:
        st.warning("No hay usuarios cargados en la base de datos.")
        st.stop()

    with st.sidebar:
        st.header("Filtros")
        usuario_map = {row["nombre"]: int(row["id"]) for _, row in usuarios_df.iterrows()}
        usuario_nombre = st.selectbox("Usuario", list(usuario_map.keys()))
        usuario_id = usuario_map[usuario_nombre]

        min_f, max_f = repo.get_rango_fechas_usuario(usuario_id)
        fecha_desde = st.date_input("Desde", value=min_f, min_value=date(2020, 1, 1), max_value=max_f)
        fecha_hasta = st.date_input("Hasta", value=max_f, min_value=fecha_desde, max_value=date(2030, 12, 31))

        categorias_df = repo.get_categorias(solo_activas=False)
        todas_cats = list(categorias_df["nombre"])
        cats_seleccionadas = st.multiselect(
            "Categorías (detalle y anomalías)",
            options=todas_cats,
            default=todas_cats,
        )

        st.divider()
        st.subheader("Parámetros analíticos")
        hormiga_pct = st.slider("Tope gasto hormiga (% del ingreso)", 0.5, 5.0, 2.0, 0.5) / 100.0
        hormiga_freq = st.slider("Frecuencia mínima mensual (hormiga)", 2, 10, 4, 1)
        umbral_z = st.slider("Umbral de anomalía (desvíos estándar)", 1.5, 3.5, 2.0, 0.25)

    meses_disp = repo.get_meses_disponibles(usuario_id)
    mes_actual = meses_disp[0] if meses_disp else date.today().replace(day=1)

    tab_resumen, tab_habitos, tab_horas, tab_gestion = st.tabs(
        ["Resumen y proyección", "Hábitos y patrones", "Horas y anomalías", "Carga y gestión"]
    )

    with tab_resumen:
        real_df = repo.get_gasto_real_vs_nominal(usuario_id, fecha_desde, fecha_hasta)
        fijos_df = repo.get_fijos_vs_variables(usuario_id, fecha_desde, fecha_hasta)
        proy_df = repo.get_proyeccion_fin_de_mes(usuario_id, mes_actual)
        rachas_df = repo.get_rachas(usuario_id, fecha_desde, fecha_hasta)
        presup_df = repo.get_alertas_presupuesto(usuario_id, mes_actual)

        col1, col2, col3, col4 = st.columns(4)
        if not real_df.empty:
            ultimo = real_df.iloc[-1]
            delta_real = f"{ultimo['variacion_real_pct']:+.2f}% real" if pd.notna(ultimo["variacion_real_pct"]) else None
            col1.metric("Último mes (nominal)", fmt_ars(ultimo["gasto_nominal"]), delta_real)
            col2.metric("Promedio mensual real", fmt_ars(real_df["gasto_real"].mean()))
        else:
            col1.metric("Último mes (nominal)", "-")
            col2.metric("Promedio mensual real", "-")

        if not proy_df.empty:
            p = proy_df.iloc[0]
            col3.metric(
                f"Proyección {pd.to_datetime(p['mes']).strftime('%m/%Y')}",
                fmt_ars(p["gasto_total_proyectado"]),
                f"Saldo: {fmt_ars(p['saldo_proyectado'])}",
            )
        else:
            col3.metric("Proyección cierre", "-")

        if not rachas_df.empty:
            r = rachas_df.iloc[0]
            col4.metric(
                "Racha sin prescindibles",
                f"{int(r['racha_actual_dias'])} días",
                f"Récord: {int(r['mejor_racha_dias'])} días",
            )
        else:
            col4.metric("Racha sin prescindibles", "-")

        if not proy_df.empty:
            p = proy_df.iloc[0]
            alerta = p["estado_alerta"]
            nota_est = " (ingreso estimado del mes anterior)" if p["ingreso_es_estimado"] else ""
            detalle_proy = (
                f"Día {int(p['dias_transcurridos'])}/{int(p['dias_del_mes'])} · "
                f"Fijos esperados: {fmt_ars(p['fijos_proyectados'])} · "
                f"Ritmo variable: {fmt_ars(p['ritmo_diario_variable'])}/día → "
                f"Total proyectado: {fmt_ars(p['gasto_total_proyectado'])} vs. "
                f"Ingreso: {fmt_ars(p['ingreso_referencia'])}{nota_est}."
            )
            if alerta == "DEFICIT_PROYECTADO":
                st.error(f"Alerta de déficit proyectado ({fmt_ars(p['saldo_proyectado'])}). {detalle_proy}")
            elif alerta == "MARGEN_AJUSTADO":
                st.warning(f"Margen ajustado al cierre del mes ({fmt_ars(p['saldo_proyectado'])}). {detalle_proy}")
            elif alerta == "OK":
                st.success(f"Proyección equilibrada ({fmt_ars(p['saldo_proyectado'])} de saldo estimado). {detalle_proy}")
            else:
                st.info("Sin ingresos registrados para proyectar saldo de fin de mes.")

        c_izq, c_der = st.columns(2)
        with c_izq:
            if not real_df.empty:
                real_df["mes_label"] = pd.to_datetime(real_df["mes"]).dt.strftime("%Y-%m")
                mes_base_str = pd.to_datetime(real_df["mes_base"].iloc[0]).strftime("%m/%Y")
                fig_ipc = go.Figure()
                fig_ipc.add_trace(
                    go.Scatter(
                        x=real_df["mes_label"],
                        y=real_df["gasto_nominal"],
                        mode="lines+markers",
                        name="Gasto nominal",
                        line=dict(color="#94A3B8", width=2, dash="dash"),
                    )
                )
                fig_ipc.add_trace(
                    go.Scatter(
                        x=real_df["mes_label"],
                        y=real_df["gasto_real"],
                        mode="lines+markers",
                        name=f"Gasto real (pesos {mes_base_str})",
                        line=dict(color="#3B82F6", width=3),
                    )
                )
                st.plotly_chart(
                    style_fig(fig_ipc, "Gasto nominal vs. real ajustado por IPC", "ARS"),
                    use_container_width=True,
                )
            else:
                st.info("Sin datos de gastos con IPC en el período seleccionado.")

        with c_der:
            if not fijos_df.empty:
                fijos_df["mes_label"] = pd.to_datetime(fijos_df["mes"]).dt.strftime("%Y-%m")
                fig_fv = go.Figure()
                fig_fv.add_trace(
                    go.Bar(name="Gasto fijo", x=fijos_df["mes_label"], y=fijos_df["gasto_fijo"], marker_color="#1D4ED8")
                )
                fig_fv.add_trace(
                    go.Bar(name="Gasto variable", x=fijos_df["mes_label"], y=fijos_df["gasto_variable"], marker_color="#38BDF8")
                )
                fig_fv.add_trace(
                    go.Scatter(
                        name="Ingreso",
                        x=fijos_df["mes_label"],
                        y=fijos_df["ingreso_total"],
                        mode="lines+markers",
                        line=dict(color="#22C55E", width=3),
                    )
                )
                fig_fv.update_layout(barmode="stack")
                st.plotly_chart(
                    style_fig(fig_fv, "Estructura de gastos (fijos vs. variables) e ingresos", "ARS"),
                    use_container_width=True,
                )
            else:
                st.info("Sin movimientos en el período seleccionado.")

        st.subheader(f"Presupuestos del mes ({pd.to_datetime(mes_actual).strftime('%m/%Y')})")
        if not presup_df.empty:
            for _, row in presup_df.iterrows():
                pct = float(row["pct_consumido"])
                estado = row["estado_alerta"]
                prefijo = "🔴" if estado == "EXCEDIDO" else ("🟡" if estado == "PROXIMO_AL_LIMITE" else "🟢")
                p_col1, p_col2 = st.columns([3, 1])
                with p_col1:
                    st.write(
                        f"{prefijo} **{row['categoria']}** — {fmt_ars(row['monto_gastado'])} / {fmt_ars(row['monto_tope'])} ({pct:.1f}%)"
                    )
                    st.progress(min(pct / 100.0, 1.0))
                with p_col2:
                    st.caption(f"Estado: {estado.replace('_', ' ')} | Restante: {fmt_ars(row['monto_restante'])}")
        else:
            st.info("No hay presupuestos cargados para el mes actual. Podés definirlos en la pestaña Carga y gestión.")

    with tab_habitos:
        est_df = repo.get_estacionalidad(usuario_id, fecha_desde, fecha_hasta)
        hormiga_df = repo.get_gasto_hormiga(usuario_id, fecha_desde, fecha_hasta, hormiga_pct, hormiga_freq)
        rachas_df = repo.get_rachas(usuario_id, fecha_desde, fecha_hasta)

        c1, c2 = st.columns(2)
        with c1:
            dow_df = est_df[est_df["dimension"] == "dia_semana"] if not est_df.empty else pd.DataFrame()
            if not dow_df.empty:
                fig_dow = px.bar(
                    dow_df,
                    x="etiqueta",
                    y="gasto_promedio_diario",
                    color="gasto_promedio_diario",
                    color_continuous_scale="Blues",
                    labels={"etiqueta": "Día", "gasto_promedio_diario": "Promedio diario (ARS)"},
                )
                fig_dow.update_coloraxes(showscale=False)
                st.plotly_chart(
                    style_fig(fig_dow, "Gasto variable promedio por día de la semana", "ARS"),
                    use_container_width=True,
                )
            else:
                st.info("Sin gastos variables para analizar por día de la semana.")

        with c2:
            mom_df = est_df[est_df["dimension"] == "momento_mes"] if not est_df.empty else pd.DataFrame()
            if not mom_df.empty:
                fig_mom = px.bar(
                    mom_df,
                    x="etiqueta",
                    y="gasto_promedio_diario",
                    text_auto=".0f",
                    color="etiqueta",
                    color_discrete_sequence=["#EF4444", "#3B82F6", "#10B981"],
                    labels={"etiqueta": "Momento del mes", "gasto_promedio_diario": "Promedio diario (ARS)"},
                )
                fig_mom.update_layout(showlegend=False)
                st.plotly_chart(
                    style_fig(fig_mom, "Semana posterior al cobro vs. última semana del mes", "ARS"),
                    use_container_width=True,
                )
            else:
                st.info("Sin datos suficientes para comparar momentos del mes.")

        st.subheader("Gasto hormiga detectado (prescindible)")
        if not hormiga_df.empty:
            hormiga_df["mes_label"] = pd.to_datetime(hormiga_df["mes"]).dt.strftime("%Y-%m")
            fig_h = px.bar(
                hormiga_df,
                x="mes_label",
                y="acumulado_mensual",
                color="categoria",
                barmode="group",
                labels={"mes_label": "Mes", "acumulado_mensual": "Acumulado mensual (ARS)", "categoria": "Categoría"},
            )
            st.plotly_chart(
                style_fig(fig_h, "Evolución mensual del gasto hormiga", "ARS"),
                use_container_width=True,
            )
            st.dataframe(
                hormiga_df[
                    [
                        "mes_label",
                        "categoria",
                        "cantidad_compras",
                        "ticket_promedio",
                        "acumulado_mensual",
                        "pct_ingreso_mensual",
                        "proyeccion_anual",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No se detectó gasto hormiga con los umbrales actuales.")

        if not rachas_df.empty:
            r = rachas_df.iloc[0]
            st.subheader("Racha sin gastos prescindibles")
            rc1, rc2, rc3 = st.columns(3)
            rc1.metric("Racha actual", f"{int(r['racha_actual_dias'])} días")
            rc2.metric("Mejor racha histórica", f"{int(r['mejor_racha_dias'])} días")
            rc3.metric("Último gasto prescindible", str(r["ultimo_gasto_prescindible"] or "-"))
            if pd.notna(r["inicio_mejor_racha"]):
                st.caption(
                    f"Mejor racha registrada entre {r['inicio_mejor_racha']} y {r['fin_mejor_racha']} (corte al {r['fecha_corte']})."
                )

    with tab_horas:
        horas_df = repo.get_costo_horas_trabajo(usuario_id, fecha_desde, fecha_hasta)
        anom_df = repo.get_gastos_anomalos(usuario_id, fecha_desde, fecha_hasta, umbral_z)

        if not horas_df.empty and cats_seleccionadas:
            horas_df = horas_df[horas_df["categoria"].isin(cats_seleccionadas)]
        if not anom_df.empty and cats_seleccionadas:
            anom_df = anom_df[anom_df["categoria"].isin(cats_seleccionadas)]

        st.subheader("Costo de compras en horas de trabajo")
        if not horas_df.empty:
            if horas_df["es_estimado"].any():
                st.warning(
                    "Algunos meses aún no tienen ingresos cargados: sus horas se estimaron con el último valor hora disponible (marcados con es_estimado = True)."
                )

            por_cat = (
                horas_df.groupby("categoria", as_index=False)["horas_trabajo"]
                .sum()
                .sort_values("horas_trabajo", ascending=True)
            )
            fig_hrs = px.bar(
                por_cat,
                x="horas_trabajo",
                y="categoria",
                orientation="h",
                color="horas_trabajo",
                color_continuous_scale="Teal",
                labels={"horas_trabajo": "Horas de trabajo", "categoria": "Categoría"},
            )
            fig_hrs.update_coloraxes(showscale=False)
            st.plotly_chart(
                style_fig(fig_hrs, "Total de horas de trabajo destinadas por categoría", ""),
                use_container_width=True,
            )

            st.dataframe(
                horas_df[
                    [
                        "fecha",
                        "categoria",
                        "medio_pago",
                        "descripcion",
                        "monto",
                        "valor_hora_aplicado",
                        "horas_trabajo",
                        "es_estimado",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No hay gastos para mostrar con los filtros aplicados.")

        st.subheader(f"Gastos anómalos detectados (z-score ≥ {umbral_z})")
        if not anom_df.empty:
            st.dataframe(
                anom_df[
                    [
                        "fecha",
                        "categoria",
                        "descripcion",
                        "monto",
                        "promedio_categoria",
                        "desvio_categoria",
                        "z_score",
                    ]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.success("No se detectaron gastos anómalos para el umbral seleccionado.")

    with tab_gestion:
        sub_gasto, sub_ingreso, sub_csv, sub_catalogos = st.tabs(
            ["Nuevo gasto", "Nuevo ingreso", "Importar CSV", "Categorías, IPC y presupuestos"]
        )

        cats_activas = repo.get_categorias(solo_activas=True)
        mps_activos = repo.get_medios_pago(solo_activos=True)

        with sub_gasto:
            with st.form("form_nuevo_gasto", clear_on_submit=True):
                g_c1, g_c2 = st.columns(2)
                g_fecha = g_c1.date_input("Fecha", value=date.today())
                g_monto = g_c2.number_input("Monto (ARS)", min_value=1.0, step=500.0, value=10000.0)
                g_cat_map = {r["nombre"]: int(r["id"]) for _, r in cats_activas.iterrows()}
                g_mp_map = {r["nombre"]: int(r["id"]) for _, r in mps_activos.iterrows()}
                g_cat = g_c1.selectbox("Categoría activa", list(g_cat_map.keys()))
                g_mp = g_c2.selectbox("Medio de pago", list(g_mp_map.keys()))
                g_desc = st.text_input("Descripción (opcional)")
                if st.form_submit_button("Registrar gasto"):
                    repo.insert_gasto(usuario_id, g_cat_map[g_cat], g_mp_map[g_mp], g_monto, g_fecha, g_desc)
                    st.success("Gasto registrado correctamente.")
                    st.rerun()

        with sub_ingreso:
            with st.form("form_nuevo_ingreso", clear_on_submit=True):
                i_c1, i_c2, i_c3 = st.columns(3)
                i_fecha = i_c1.date_input("Fecha de cobro", value=date.today())
                i_monto = i_c2.number_input("Monto neto (ARS)", min_value=1.0, step=10000.0, value=1500000.0)
                i_horas = i_c3.number_input("Horas trabajadas", min_value=1.0, max_value=744.0, step=1.0, value=160.0)
                i_desc = st.text_input("Descripción (ej. Sueldo mensual)")
                if st.form_submit_button("Registrar ingreso"):
                    repo.insert_ingreso(usuario_id, i_monto, i_fecha, i_horas, i_desc)
                    st.success("Ingreso registrado correctamente.")
                    st.rerun()

        with sub_csv:
            st.write("Formato requerido: `fecha, categoria, medio_pago, monto, descripcion` (opcional).")
            archivo = st.file_uploader("Seleccionar archivo CSV", type=["csv"])
            if archivo is not None:
                df_preview = pd.read_csv(archivo)
                st.dataframe(df_preview.head(10), use_container_width=True, hide_index=True)
                if st.button("Validar e importar gastos"):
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
                st.markdown("#### Categorías")
                with st.form("form_nueva_cat", clear_on_submit=True):
                    c_nom = st.text_input("Nombre")
                    c_tipo = st.selectbox("Tipo", ["variable", "fijo"])
                    c_presc = st.checkbox("Prescindible", value=True)
                    if st.form_submit_button("Crear categoría"):
                        try:
                            repo.create_categoria(c_nom, c_tipo, c_presc)
                            st.success("Categoría creada.")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Error al crear categoría: {exc}")

                todas_df = repo.get_categorias(solo_activas=False)
                cat_toggle_map = {
                    f"{r['nombre']} ({'Activa' if r['activa'] else 'Inactiva'})": (int(r["id"]), bool(r["activa"]))
                    for _, r in todas_df.iterrows()
                }
                cat_sel = st.selectbox("Activar / desactivar categoría", list(cat_toggle_map.keys()))
                if st.button("Cambiar estado"):
                    cid, activa_actual = cat_toggle_map[cat_sel]
                    repo.toggle_categoria(cid, not activa_actual)
                    st.rerun()

            with ipc_col:
                st.markdown("#### IPC mensual")
                with st.form("form_ipc", clear_on_submit=True):
                    ipc_mes = st.date_input("Mes (se guarda día 01)", value=date.today().replace(day=1))
                    ipc_ind = st.number_input("Índice nivel general", min_value=1.0, step=10.0, value=9500.0, format="%.4f")
                    ipc_fuente = st.text_input("Fuente", value="INDEC")
                    if st.form_submit_button("Guardar IPC"):
                        repo.upsert_ipc(ipc_mes, ipc_ind, ipc_fuente)
                        st.success("IPC actualizado.")
                        st.rerun()
                st.dataframe(repo.get_ipc_mensual(), use_container_width=True, hide_index=True)

            with pre_col:
                st.markdown("#### Presupuestos mensuales")
                with st.form("form_presup", clear_on_submit=True):
                    pr_cat_map = {r["nombre"]: int(r["id"]) for _, r in cats_activas.iterrows()}
                    pr_cat = st.selectbox("Categoría", list(pr_cat_map.keys()))
                    pr_mes = st.date_input("Mes presupuesto", value=mes_actual)
                    pr_tope = st.number_input("Monto tope (ARS)", min_value=1000.0, step=5000.0, value=150000.0)
                    if st.form_submit_button("Guardar presupuesto"):
                        repo.upsert_presupuesto(usuario_id, pr_cat_map[pr_cat], pr_mes, pr_tope)
                        st.success("Presupuesto guardado.")
                        st.rerun()


if __name__ == "__main__":
    main()
