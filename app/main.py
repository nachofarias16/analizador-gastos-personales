from datetime import date
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st

from app import charts
from app import components as ui
from app import db
from app import repository as repo


st.set_page_config(
    page_title="Platapp · Analizador de gastos personales",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
        [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
        button.step-up, button.step-down { display: none !important; }
        .block-container {
            max-width: 1120px;
            padding-top: 1.5rem;
            padding-bottom: 3rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def _bootstrap_db() -> bool:
    return db.ensure_database_initialized()


def main() -> None:
    ui.inject_live_thousands_formatter()

    try:
        _bootstrap_db()
        usuarios_df = repo.get_usuarios()
    except Exception as exc:
        st.error(f"No se pudo conectar a PostgreSQL: {exc}")
        st.stop()

    if "mostrar_onboarding" not in st.session_state:
        st.session_state["mostrar_onboarding"] = True
    if "ob_step" not in st.session_state:
        st.session_state["ob_step"] = 1
    if "modo_vista" not in st.session_state:
        st.session_state["modo_vista"] = "Inicio"
    if "usuario_id" not in st.session_state and not usuarios_df.empty:
        st.session_state["usuario_id"] = int(usuarios_df.iloc[0]["id"])

    if st.session_state["mostrar_onboarding"]:
        st.markdown(
            """
            <style>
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

    usuario_id = st.session_state["usuario_id"]
    usuario_row = usuario_map[usuario_id]
    usuario_nombre = str(usuario_row["nombre"])
    hormiga_guardada = float(usuario_row["hormiga_pct_tope"])
    horas_sem_guardadas = float(usuario_row["horas_semanales"])

    # Barra superior fija: marca Platapp + navegación segmentada + selector de perfil.
    nav_brand, nav_tabs, nav_user = st.columns([0.24, 0.50, 0.26], vertical_alignment="center")
    with nav_brand:
        st.markdown(
            '<div style="font-size:1.35rem;font-weight:800;letter-spacing:-0.02em;color:#F8FAFC;">'
            'Plat<span style="color:#60A5FA;">app</span>'
            "</div>",
            unsafe_allow_html=True,
        )
    with nav_tabs:
        opciones_vista = ["Inicio", "Estadísticas", "Movimientos"]
        actual = st.session_state.get("modo_vista", "Inicio")
        if actual not in opciones_vista:
            actual = "Inicio"
        modo = st.segmented_control(
            "Navegación",
            options=opciones_vista,
            default=actual,
            selection_mode="single",
            label_visibility="collapsed",
            key="nav_segmented",
        )
        if modo is None:
            modo = actual
        st.session_state["modo_vista"] = modo
    with nav_user:
        with st.popover(f"👤 {usuario_nombre}", use_container_width=True):
            ids_lista = list(usuario_map.keys())
            nuevo_uid = st.selectbox(
                "Cambiar de perfil",
                options=ids_lista,
                index=ids_lista.index(usuario_id),
                format_func=lambda uid: str(usuario_map[uid]["nombre"]),
                key="popover_perfil_sel",
            )
            if nuevo_uid != usuario_id:
                st.session_state["usuario_id"] = nuevo_uid
                st.rerun()
            if st.button("Crear perfil / iniciar sesión", use_container_width=True):
                st.session_state["ob_step"] = 1
                st.session_state["mostrar_onboarding"] = True
                st.rerun()

    st.markdown(
        '<hr style="margin: 6px 0 20px 0; border: none; border-top: 1px solid rgba(148,163,184,0.14);">',
        unsafe_allow_html=True,
    )

    min_f, max_f = repo.get_rango_fechas_usuario(usuario_id)
    meses_disp = repo.get_meses_disponibles(usuario_id)
    mes_actual = meses_disp[0] if meses_disp else date.today().replace(day=1)
    ingreso_ref = repo.get_ultimo_ingreso_mensual(usuario_id)
    cats_activas = repo.get_categorias(solo_activas=True)
    mps_activos = repo.get_medios_pago(solo_activos=True)

    if st.session_state.get("abrir_nuevo_gasto"):
        st.session_state["abrir_nuevo_gasto"] = False
        ui.render_nuevo_gasto_dialog(usuario_id, cats_activas, mps_activos, repo)

    if st.session_state.get("abrir_nuevo_fijo"):
        st.session_state["abrir_nuevo_fijo"] = False
        ui.render_nuevo_fijo_dialog(usuario_id, cats_activas, mps_activos, repo)

    if st.session_state.get("fijo_a_pagar"):
        fijo_sel = st.session_state.pop("fijo_a_pagar")
        ui.render_pagar_fijo_dialog(usuario_id, fijo_sel, repo)

    if modo == "Inicio":
        proy_df = repo.get_proyeccion_fin_de_mes(usuario_id, mes_actual)
        rachas_df = repo.get_rachas(usuario_id, min_f, max_f)
        horas_df = repo.get_costo_horas_trabajo(usuario_id, min_f, max_f)
        presup_df = repo.get_alertas_presupuesto(usuario_id, mes_actual)
        fijos_rec_df = repo.get_fijos_recurrentes_mes(usuario_id, mes_actual)

        head_izq, head_der = st.columns([0.60, 0.40], vertical_alignment="center")
        with head_izq:
            st.markdown(
                f'<h2 style="margin:0;font-weight:700;color:#F8FAFC;">Hola, {usuario_nombre}</h2>',
                unsafe_allow_html=True,
            )
        with head_der:
            b_gasto, b_fijo = st.columns(2)
            if b_gasto.button("+ Registrar gasto", type="primary", use_container_width=True):
                st.session_state["abrir_nuevo_gasto"] = True
                st.rerun()
            if b_fijo.button("+ Gasto fijo", use_container_width=True):
                st.session_state["abrir_nuevo_fijo"] = True
                st.rerun()

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

        if not proy_df.empty:
            p = proy_df.iloc[0]
            gastado_mes = float(p["fijos_pagados"]) + float(p["variable_acumulado"])
            fijos_pend = float(p["fijos_pendientes_estimados"])
            ing_mes = float(p["ingreso_referencia"]) if pd.notna(p["ingreso_referencia"]) else 0.0
            saldo_disp = ing_mes - gastado_mes - fijos_pend if ing_mes > 0 else None
            saldo_proy = float(p["saldo_proyectado"]) if pd.notna(p["saldo_proyectado"]) else None
            ui.render_balance_hero(
                saldo_disponible=saldo_disp,
                ingreso_mes=ing_mes,
                gastado_mes=gastado_mes,
                fijos_pendientes=fijos_pend,
                saldo_proyectado=saldo_proy,
                ingreso_estimado=bool(p["ingreso_es_estimado"]),
            )
        else:
            ui.render_balance_hero(
                saldo_disponible=ingreso_ref if ingreso_ref > 0 else None,
                ingreso_mes=ingreso_ref,
                gastado_mes=0.0,
            )

        if not fijos_rec_df.empty:
            pendientes = fijos_rec_df[~fijos_rec_df["pagado"]]
            if not pendientes.empty:
                with st.container(border=True):
                    st.markdown("##### Gastos fijos pendientes este mes")
                    for _, frow in pendientes.iterrows():
                        origen_txt = (
                            "Estimado por historial"
                            if frow["origen_estimacion"] == "HISTORIAL_REAL"
                            else "Estimado inicial"
                        )
                        fc1, fc2, fc3 = st.columns([0.55, 0.25, 0.20], vertical_alignment="center")
                        fc1.markdown(
                            f"**{frow['nombre']}** · día {int(frow['dia_vencimiento'])}  \n"
                            f"<span style='font-size:0.8rem;color:#94A3B8;'>{origen_txt}</span>",
                            unsafe_allow_html=True,
                        )
                        fc2.markdown(f"**{ui.fmt_ars(frow['monto_estimado_mes'])}**")
                        if fc3.button(
                            "Marcar pagado",
                            key=f"pagar_fijo_{int(frow['recurrente_id'])}",
                            use_container_width=True,
                        ):
                            st.session_state["fijo_a_pagar"] = frow.to_dict()
                            st.rerun()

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

        col_movs, col_lim = st.columns([0.62, 0.38])
        with col_movs:
            st.subheader("Últimos gastos")
            if not horas_df.empty:
                ui.render_recent_expenses_list(horas_df.head(6))
            else:
                with st.container(border=True):
                    st.write(
                        "Todavía no registraste gastos. Tocá **+ Registrar gasto** arriba o subí un CSV en *Movimientos*."
                    )

        with col_lim:
            st.subheader("Límites del mes")
            if not presup_df.empty:
                with st.container(border=True):
                    for _, row in presup_df.iterrows():
                        pct = float(row["pct_consumido"])
                        restante = float(row["monto_restante"])
                        estado = row["estado_alerta"]
                        icono = "🔴" if estado == "EXCEDIDO" else ("🟡" if estado == "PROXIMO_AL_LIMITE" else "🟢")
                        nota = (
                            f"Pasado por {ui.fmt_ars(abs(restante))}"
                            if restante < 0
                            else f"Quedan {ui.fmt_ars(restante)}"
                        )
                        st.write(f"{icono} **{row['categoria']}** · {nota}")
                        st.progress(min(pct / 100.0, 1.0))
            else:
                with st.container(border=True):
                    st.write("Sin límites definidos todavía. Podés crearlos en *Movimientos*.")

    elif modo == "Estadísticas":
        st_izq, st_der = st.columns([0.75, 0.25], vertical_alignment="center")
        with st_izq:
            st.markdown(
                f'<h2 style="margin:0;font-weight:700;color:#F8FAFC;">Estadísticas de {usuario_nombre}</h2>',
                unsafe_allow_html=True,
            )
        with st_der:
            with st.popover("⚙️ Filtros", use_container_width=True):
                fecha_desde = st.date_input("Desde", value=min_f, min_value=date(2020, 1, 1), max_value=max_f)
                fecha_hasta = st.date_input("Hasta", value=max_f, min_value=fecha_desde, max_value=date(2030, 12, 31))
                categorias_df = repo.get_categorias(solo_activas=False)
                todas_cats = list(categorias_df["nombre"])
                cats_seleccionadas = st.multiselect("Rubros", options=todas_cats, default=todas_cats)
                nivel_anom = st.select_slider(
                    "Sensibilidad de alertas",
                    options=["Relajada", "Normal", "Estricta"],
                    value="Normal",
                )
                umbral_z = {"Relajada": 2.5, "Normal": 2.0, "Estricta": 1.5}[nivel_anom]
                hormiga_freq = st.slider("Compras mínimas al mes (hormiga)", 2, 10, 4, 1)

        tab_resumen, tab_habitos, tab_horas = st.tabs(
            ["Inflación y fijos", "Gasto hormiga y hábitos", "Horas de trabajo y alertas"]
        )

        with tab_resumen:
            real_df = repo.get_gasto_real_vs_nominal(usuario_id, fecha_desde, fecha_hasta)
            fijos_df = repo.get_fijos_vs_variables(usuario_id, fecha_desde, fecha_hasta)

            c_izq, c_der = st.columns(2)
            with c_izq:
                with st.container(border=True):
                    ui.render_section_header(
                        "¿Gastaste más o solo subieron los precios?",
                        "Gasto real vs. gasto en pesos del momento",
                        "La línea violeta trae todos tus meses a precios del último mes usando el IPC: "
                        "si sube, realmente consumiste más; si baja, solo subieron los precios.",
                    )
                    if not real_df.empty:
                        st.plotly_chart(
                            charts.chart_real_vs_nominal(real_df),
                            use_container_width=True,
                            config=charts.PLOTLY_CONFIG,
                        )
                    else:
                        st.info("Sin gastos con datos de inflación en este período.")

            with c_der:
                with st.container(border=True):
                    ui.render_section_header(
                        "¿Cuánto se va en fijos y cuánto queda libre?",
                        "Gastos fijos vs. variables",
                        "Los gastos fijos ya están comprometidos al arrancar el mes; compararlos contra la línea verde (tu ingreso) muestra tu margen real.",
                    )
                    if not fijos_df.empty:
                        st.plotly_chart(
                            charts.chart_fijos_vs_variables(fijos_df),
                            use_container_width=True,
                            config=charts.PLOTLY_CONFIG,
                        )
                    else:
                        st.info("Sin movimientos suficientes para graficar.")

        with tab_habitos:
            with st.container(border=True):
                ui.render_hormiga_clickable_heading()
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
                    ultimo_mes_h = hormiga_df["mes"].max()
                    mes_reciente_h = float(hormiga_df[hormiga_df["mes"] == ultimo_mes_h]["acumulado_mensual"].sum())
                    st.caption(
                        f"Último mes: **{ui.fmt_ars(mes_reciente_h)}** en gastos hormiga "
                        f"(proyectado a 1 año: **{ui.fmt_ars(mes_reciente_h * 12)}**)."
                    )
                    st.plotly_chart(
                        charts.chart_gasto_hormiga(hormiga_df),
                        use_container_width=True,
                        config=charts.PLOTLY_CONFIG,
                    )
                else:
                    st.success("No se detectaron gastos hormiga con este límite.")

            est_df = repo.get_estacionalidad(usuario_id, fecha_desde, fecha_hasta)
            c1, c2 = st.columns(2)
            with c1:
                with st.container(border=True):
                    ui.render_section_header(
                        "¿Qué días de la semana gastás más?",
                        "Patrón semanal",
                        "Promedio de gasto variable por día de la semana (resalta tus días pico).",
                    )
                    dow_df = est_df[est_df["dimension"] == "dia_semana"] if not est_df.empty else pd.DataFrame()
                    if not dow_df.empty:
                        st.plotly_chart(
                            charts.chart_dia_semana(dow_df),
                            use_container_width=True,
                            config=charts.PLOTLY_CONFIG,
                        )

            with c2:
                with st.container(border=True):
                    ui.render_section_header(
                        "¿Cuándo gastás más en el mes?",
                        "Efecto día de cobro",
                        "Compara el gasto diario de la semana posterior al cobro contra la última semana del mes.",
                    )
                    mom_df = est_df[est_df["dimension"] == "momento_mes"] if not est_df.empty else pd.DataFrame()
                    if not mom_df.empty:
                        st.plotly_chart(
                            charts.chart_momento_mes(mom_df),
                            use_container_width=True,
                            config=charts.PLOTLY_CONFIG,
                        )

        with tab_horas:
            horas_df = repo.get_costo_horas_trabajo(usuario_id, fecha_desde, fecha_hasta)
            anom_df = repo.get_gastos_anomalos(usuario_id, fecha_desde, fecha_hasta, umbral_z)
            if not horas_df.empty and cats_seleccionadas:
                horas_df = horas_df[horas_df["categoria"].isin(cats_seleccionadas)]
            if not anom_df.empty and cats_seleccionadas:
                anom_df = anom_df[anom_df["categoria"].isin(cats_seleccionadas)]

            with st.container(border=True):
                ui.render_section_header(
                    "¿Cuántas horas de tu trabajo costó cada rubro?",
                    "El precio en tiempo trabajado",
                    "Dividimos tu ingreso mensual por las horas trabajadas para expresar cada compra en horas reales.",
                )
                if not horas_df.empty:
                    if horas_df["es_estimado"].any():
                        mes_ref = pd.to_datetime(
                            horas_df[horas_df["es_estimado"]]["mes_ingreso_referencia"].iloc[0]
                        ).strftime("%m/%Y")
                        vh_ref = float(horas_df[horas_df["es_estimado"]]["valor_hora_aplicado"].iloc[0])
                        st.info(
                            f"Todavía no cargaste tu ingreso del último mes; usamos como referencia tu hora de {mes_ref} ({ui.fmt_ars(vh_ref)}/h)."
                        )

                    por_cat = horas_df.groupby("categoria", as_index=False)["horas_trabajo"].sum()
                    st.plotly_chart(
                        charts.chart_horas_por_rubro(por_cat),
                        use_container_width=True,
                        config=charts.PLOTLY_CONFIG,
                    )
                else:
                    st.info("No hay gastos para mostrar con los filtros elegidos.")

            with st.container(border=True):
                ui.render_section_header(
                    "Compras fuera de lo común",
                    "Detección de gastos atípicos",
                    "Destaca compras muy por encima de tu promedio habitual dentro del mismo rubro.",
                )
                if not anom_df.empty:
                    for _, row in anom_df.iterrows():
                        veces = float(row["monto"]) / float(row["promedio_categoria"]) if row["promedio_categoria"] else 0
                        st.warning(
                            f"**{row['fecha']} · {row['categoria']}** — {row['descripcion'] or 'Sin detalle'}: "
                            f"gastaste **{ui.fmt_ars(row['monto'])}** "
                            f"({veces:.1f}x tu promedio habitual de {ui.fmt_ars(row['promedio_categoria'])})."
                        )
                else:
                    st.success("No aparecieron compras fuera de lo común.")

    else:
        st.markdown(
            '<h2 style="margin:0 0 12px 0;font-weight:700;color:#F8FAFC;">Movimientos y configuración</h2>',
            unsafe_allow_html=True,
        )
        sub_gasto, sub_fijos, sub_ingreso, sub_csv, sub_catalogos = st.tabs(
            ["Nuevo gasto", "Gastos fijos", "Nuevo ingreso", "Importar CSV", "Rubros, IPC y límites"]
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

        with sub_fijos:
            st.caption(
                "Definí tus compromisos fijos mensuales. Platapp los descuenta automáticamente de tu disponible "
                "y estima su monto a partir de meses anteriores ajustados por IPC."
            )
            f_cats_fijas = cats_activas[cats_activas["tipo"] == "fijo"]
            if f_cats_fijas.empty:
                f_cats_fijas = cats_activas

            with st.form("form_nuevo_fijo_rec", clear_on_submit=True):
                fr1, fr2 = st.columns(2)
                fr_nombre = fr1.text_input("Nombre del compromiso", placeholder="Ej. Alquiler o Cuota colegio")
                fr_monto_txt = fr2.text_input("Monto estimado inicial (ARS)", placeholder="Ej. 450.000")
                fr_cat_map = {r["nombre"]: int(r["id"]) for _, r in f_cats_fijas.iterrows()}
                fr_mp_map = {r["nombre"]: int(r["id"]) for _, r in mps_activos.iterrows()}
                fr_cat = fr1.selectbox("Rubro fijo", list(fr_cat_map.keys()))
                fr_mp = fr2.selectbox("Medio de pago habitual", list(fr_mp_map.keys()))
                fr_dia = st.number_input("Día aproximado de vencimiento", min_value=1, max_value=31, value=10)
                if st.form_submit_button("Guardar gasto fijo", type="primary"):
                    fr_monto = ui.parse_monto_libre(fr_monto_txt)
                    if not fr_nombre.strip():
                        st.error("Ingresá un nombre para el compromiso.")
                    elif fr_monto is None:
                        st.error("Ingresá un monto válido mayor a 0.")
                    else:
                        repo.insert_fijo_recurrente(
                            usuario_id,
                            fr_cat_map[fr_cat],
                            fr_mp_map[fr_mp],
                            fr_nombre,
                            fr_monto,
                            int(fr_dia),
                        )
                        st.success("Gasto fijo guardado.")
                        st.rerun()

            todos_fijos = repo.get_todos_fijos_recurrentes(usuario_id)
            if not todos_fijos.empty:
                st.markdown("#### Tus compromisos configurados")
                for _, row in todos_fijos.iterrows():
                    r1, r2, r3 = st.columns([0.58, 0.22, 0.20], vertical_alignment="center")
                    estado_lbl = "Activo" if row["activo"] else "Pausado"
                    r1.write(f"**{row['nombre']}** ({row['categoria']}) · día {int(row['dia_vencimiento'])} · *{estado_lbl}*")
                    r2.write(ui.fmt_ars(row["monto_estimado"]))
                    btn_lbl = "Pausar" if row["activo"] else "Reactivar"
                    if r3.button(btn_lbl, key=f"toggle_fijo_{int(row['id'])}", use_container_width=True):
                        repo.toggle_fijo_recurrente(int(row["id"]), not bool(row["activo"]))
                        st.rerun()
            else:
                st.info("Todavía no cargaste gastos fijos recurrentes.")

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
