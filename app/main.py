from datetime import date
from pathlib import Path
import sys
import time

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
import streamlit as st

from app import auth
from app import charts
from app import components as ui
from app import db
from app import ipc_sync
from app import repository as repo
from app import tincho


st.set_page_config(
    page_title="Platapp · Finanzas personales",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ui.inject_global_styles()


@st.cache_resource
def _bootstrap_db() -> bool:
    return db.ensure_database_initialized()


@st.cache_data(ttl=86400, show_spinner=False)
def _auto_sync_ipc() -> tuple[int, str]:
    return ipc_sync.sync_ipc_desde_indec(timeout=6)


def main() -> None:
    ui.inject_live_thousands_formatter()
    ui.inject_sound_engine(
        sound_event=st.session_state.pop("sound_event", None),
        muted=bool(st.session_state.get("sonidos_silenciados", False)),
    )

    try:
        _bootstrap_db()
        _auto_sync_ipc()
        usuarios_demo_df = repo.get_usuarios_demo()
    except Exception as exc:
        st.error(f"No se pudo conectar a PostgreSQL: {exc}")
        st.stop()

    if "mostrar_onboarding" not in st.session_state:
        st.session_state["mostrar_onboarding"] = True
    if "ob_step" not in st.session_state:
        st.session_state["ob_step"] = 1
    if "modo_vista" not in st.session_state:
        st.session_state["modo_vista"] = "Inicio"
    if "mov_subvista" not in st.session_state:
        st.session_state["mov_subvista"] = "Historial"
    if "es_sesion_demo" not in st.session_state:
        st.session_state["es_sesion_demo"] = False

    # Si inició sesión con Google OIDC, enlaza automáticamente con su cuenta privada.
    google_info = auth.get_google_user_info()
    if google_info and st.session_state.get("mostrar_onboarding") and st.session_state.get("ob_step") == 1:
        existente = repo.get_usuario_por_email(google_info["email"])
        if existente and not existente.get("es_demo"):
            st.session_state["usuario_id"] = int(existente["id"])
            st.session_state["es_sesion_demo"] = False
            st.session_state["mostrar_onboarding"] = False
        else:
            st.session_state["ob_email"] = google_info["email"]
            st.session_state["ob_nombre"] = google_info["nombre"]
            st.session_state["ob_provider"] = "google"
            st.session_state["ob_step"] = 2

    if st.session_state["mostrar_onboarding"]:
        st.markdown(
            """
            <style>
                .stApp { background: #0E1012 !important; }
            </style>
            """,
            unsafe_allow_html=True,
        )
        ui.render_onboarding_dialog(usuarios_demo_df, repo, google_disponible=auth.google_oidc_enabled())
        return

    usuario_id = st.session_state.get("usuario_id")
    usuario_row = repo.get_usuario_por_id(int(usuario_id)) if usuario_id else None
    if usuario_row is None:
        st.session_state["mostrar_onboarding"] = True
        st.rerun()

    es_demo = bool(usuario_row.get("es_demo", False))
    st.session_state["es_sesion_demo"] = es_demo
    usuario_id = int(usuario_row["id"])
    usuario_nombre = str(usuario_row["nombre"])
    usuario_email = str(usuario_row.get("email") or "")
    usuario_provider = str(usuario_row.get("auth_provider") or "local")
    hormiga_guardada = float(usuario_row["hormiga_pct_tope"])
    horas_sem_guardadas = float(usuario_row["horas_semanales"])

    # Barra superior editorial sin emojis decorativos ni sidebar.
    nav_brand, nav_tabs, nav_user = st.columns([0.22, 0.52, 0.26], vertical_alignment="center")
    with nav_brand:
        st.markdown(
            '<span data-tour-anchor="nav"></span>'
            '<div style="font-size:1.3rem;font-weight:800;letter-spacing:-0.03em;color:#F4F4F0;">'
            'Plat<span style="color:#10B981;">app</span>'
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
            key=f"nav_seg_{actual}",
        )
        if modo is not None and modo != actual:
            st.session_state["modo_vista"] = modo
            st.rerun()
        modo = actual
    with nav_user:
        etiqueta_user = f"{usuario_nombre} · Demo" if es_demo else usuario_nombre
        with st.popover(etiqueta_user, use_container_width=True):
            if es_demo:
                demo_map = {int(r["id"]): str(r["nombre"]) for _, r in usuarios_demo_df.iterrows()}
                ids_demo = list(demo_map.keys())
                if usuario_id in ids_demo:
                    nuevo_uid = st.selectbox(
                        "Cuenta demo",
                        options=ids_demo,
                        index=ids_demo.index(usuario_id),
                        format_func=lambda uid: demo_map[uid],
                        key="popover_demo_sel",
                    )
                    if nuevo_uid != usuario_id:
                        st.session_state["usuario_id"] = nuevo_uid
                        st.rerun()
                if st.button("Recorrido guiado", use_container_width=True):
                    st.session_state["modo_vista"] = "Inicio"
                    st.session_state["tour_stage"] = 1
                    st.session_state["tour_run_id"] = int(st.session_state.get("tour_run_id", 0)) + 1
                    st.rerun()
                sonidos_on = st.toggle(
                    "Sonidos",
                    value=not bool(st.session_state.get("sonidos_silenciados", False)),
                    key="toggle_sonidos_demo",
                )
                st.session_state["sonidos_silenciados"] = not sonidos_on
                if st.button("Crear mi cuenta privada", type="primary", use_container_width=True):
                    st.session_state["ob_step"] = 1
                    st.session_state["mostrar_onboarding"] = True
                    st.rerun()
            else:
                if usuario_email:
                    st.caption(usuario_email)
                if st.button("Recorrido guiado", use_container_width=True):
                    st.session_state["modo_vista"] = "Inicio"
                    st.session_state["tour_stage"] = 1
                    st.session_state["tour_run_id"] = int(st.session_state.get("tour_run_id", 0)) + 1
                    st.rerun()
                sonidos_on = st.toggle(
                    "Sonidos",
                    value=not bool(st.session_state.get("sonidos_silenciados", False)),
                    key="toggle_sonidos_priv",
                )
                st.session_state["sonidos_silenciados"] = not sonidos_on
                if usuario_provider == "local":
                    if st.button("Cambiar contraseña", use_container_width=True):
                        st.session_state["abrir_cambiar_clave"] = True
                        st.rerun()
                if st.button("Cerrar sesión", use_container_width=True):
                    st.session_state.pop("usuario_id", None)
                    st.session_state["es_sesion_demo"] = False
                    st.session_state["mostrar_onboarding"] = True
                    st.session_state["ob_step"] = 1
                    if usuario_provider == "google" and auth.google_oidc_enabled():
                        st.logout()
                    else:
                        st.rerun()

    st.markdown(
        '<hr style="margin: 8px 0 20px 0; border: none; border-top: 1px solid #22262C;">',
        unsafe_allow_html=True,
    )

    min_f, max_f = repo.get_rango_fechas_usuario(usuario_id)
    meses_disp = repo.get_meses_disponibles(usuario_id)
    mes_actual = meses_disp[0] if meses_disp else date.today().replace(day=1)
    ingreso_ref = repo.get_ultimo_ingreso_mensual(usuario_id)
    tope_hormiga_actual = (
        ingreso_ref * (hormiga_guardada / 100.0) if ingreso_ref > 0 else 25000.0
    )
    cats_activas = repo.get_categorias(solo_activas=True)
    mps_activos = repo.get_medios_pago(solo_activos=True)

    # Puente invisible para los botones interactivos de Tincho (Sí / No gasto hormiga).
    pending_tincho = st.session_state.get("tincho_pending_check")
    if pending_tincho:
        with st.container():
            st.markdown('<span class="tincho-hidden-anchor"></span>', unsafe_allow_html=True)
            b_si, b_no = st.columns(2)
            if b_si.button("TINCHO_ACT_SI", key=f"tn_si_{pending_tincho['id']}"):
                st.session_state.pop("tincho_pending_check", None)
                st.session_state["tincho_toast"] = {
                    "id": int(time.time() * 1000),
                    "mood": "happy",
                    "badge": "Gasto necesario",
                    "text": "¡Bárbaro! Si era necesario no pasa nada, tu racha sigue intacta.",
                }
                st.session_state["sound_event"] = "success"
                st.rerun()
            if b_no.button("TINCHO_ACT_NO", key=f"tn_no_{pending_tincho['id']}"):
                chk = st.session_state.pop("tincho_pending_check", None)
                if chk:
                    repo.marcar_gasto_innecesario(int(chk["gasto_id"]), True)
                    n_3d = repo.count_innecesarios_ventana_3d(usuario_id, chk["fecha"])
                    ev_id = int(time.time() * 1000)
                    if n_3d >= 3:
                        st.session_state["streak_stage_event"] = {
                            "id": ev_id,
                            "type": "lost",
                            "dias": 0,
                            "nivel": "Sin racha activa",
                            "outer": "#64748B",
                            "inner": "#94A3B8",
                            "glow": "rgba(100,116,139,0.22)",
                            "text": "Se apagó la llama… juntaste 3 gastos innecesarios en 3 días. No pasa nada, mañana la volvemos a prender.",
                        }
                        st.session_state["streak_tracker"] = {
                            "usuario_id": usuario_id,
                            "tier_rank": 0,
                            "dias": 0,
                        }
                    elif n_3d == 2:
                        st.session_state["tincho_toast"] = {
                            "id": ev_id,
                            "mood": "angry",
                            "badge": "2 / 3 en 3 días",
                            "text": "¡Ojo! Ya van 2 gastos innecesarios en los últimos 3 días. Uno más y perdés la racha.",
                        }
                    else:
                        restantes = max(3 - n_3d, 1)
                        st.session_state["tincho_toast"] = {
                            "id": ev_id,
                            "mood": "worried",
                            "badge": f"{n_3d} / 3 en 3 días",
                            "text": f"Anotado. Llevás {n_3d} gasto innecesario en los últimos 3 días — te quedan {restantes} más antes de perder la racha.",
                        }
                st.rerun()

    # Modales de acción rápida.
    dialog_abierto = False
    if st.session_state.get("abrir_nuevo_gasto"):
        st.session_state["abrir_nuevo_gasto"] = False
        dialog_abierto = True
        ui.render_nuevo_gasto_dialog(
            usuario_id,
            cats_activas,
            mps_activos,
            repo,
            tope_hormiga=tope_hormiga_actual,
        )

    if st.session_state.get("abrir_nuevo_ingreso"):
        st.session_state["abrir_nuevo_ingreso"] = False
        dialog_abierto = True
        ui.render_nuevo_ingreso_dialog(usuario_id, horas_sem_guardadas, repo)

    if st.session_state.get("abrir_importar_csv"):
        st.session_state["abrir_importar_csv"] = False
        dialog_abierto = True
        ui.render_importar_csv_dialog(usuario_id, usuario_nombre, repo)

    if st.session_state.get("abrir_nuevo_fijo"):
        st.session_state["abrir_nuevo_fijo"] = False
        dialog_abierto = True
        ui.render_nuevo_fijo_dialog(usuario_id, cats_activas, mps_activos, repo)

    if st.session_state.get("fijo_a_editar"):
        fijo_ed = st.session_state.pop("fijo_a_editar")
        dialog_abierto = True
        ui.render_editar_fijo_dialog(fijo_ed, cats_activas, mps_activos, repo)

    if st.session_state.get("fijo_a_pagar"):
        fijo_sel = st.session_state.pop("fijo_a_pagar")
        dialog_abierto = True
        ui.render_pagar_fijo_dialog(usuario_id, fijo_sel, repo)

    if st.session_state.get("abrir_cambiar_clave"):
        st.session_state["abrir_cambiar_clave"] = False
        dialog_abierto = True
        ui.render_cambiar_clave_dialog(usuario_id, repo)

    tour_renderizado = False
    if modo == "Inicio":
        proy_df = repo.get_proyeccion_fin_de_mes(usuario_id, mes_actual)
        rachas_df = repo.get_rachas(usuario_id, min_f, max_f)
        horas_df = repo.get_costo_horas_trabajo(usuario_id, min_f, max_f)
        presup_df = repo.get_alertas_presupuesto(usuario_id, mes_actual)
        fijos_rec_df = repo.get_fijos_recurrentes_mes(usuario_id, mes_actual)

        # Encabezado directo con un único CTA primario.
        mes_label_hdr = pd.to_datetime(mes_actual).strftime("%m/%Y")
        head_izq, head_der = st.columns([0.76, 0.24], vertical_alignment="center")
        with head_izq:
            st.markdown(
                f'<span data-tour-anchor="inicio_header"></span>'
                f'<div style="display:flex;align-items:baseline;gap:12px;">'
                f'<h2 style="margin:0;font-weight:700;color:#F4F4F0;letter-spacing:-0.02em;">{usuario_nombre}</h2>'
                f'<span class="mono" style="font-size:0.8rem;color:#8E95A0;">Período {mes_label_hdr}</span>'
                f"</div>",
                unsafe_allow_html=True,
            )
        with head_der:
            if st.button("+ Nuevo gasto", type="primary", use_container_width=True):
                st.session_state["abrir_nuevo_gasto"] = True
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

        with st.container(border=True):
            fh_l, fh_r = st.columns([0.78, 0.22], vertical_alignment="center")
            fh_l.markdown(
                '<span data-tour-anchor="fijos"></span>'
                '<div style="font-size:0.95rem;font-weight:700;color:#F4F4F0;">Gastos fijos del mes</div>',
                unsafe_allow_html=True,
            )
            if fh_r.button("+ Agregar fijo", key="inicio_add_fijo", use_container_width=True):
                st.session_state["abrir_nuevo_fijo"] = True
                st.rerun()

            if not fijos_rec_df.empty:
                pendientes = fijos_rec_df[~fijos_rec_df["pagado"]]
                pagados_cnt = int(fijos_rec_df["pagado"].sum())
                if not pendientes.empty:
                    for _, frow in pendientes.iterrows():
                        origen_txt = (
                            "Estimado por historial e IPC"
                            if frow["origen_estimacion"] == "HISTORIAL_REAL"
                            else "Estimado inicial"
                        )
                        fc1, fc2, fc3, fc4 = st.columns([0.46, 0.22, 0.14, 0.18], vertical_alignment="center")
                        fc1.markdown(
                            f"**{frow['nombre']}** · día {int(frow['dia_vencimiento'])}  \n"
                            f"<span style='font-size:0.78rem;color:#8E95A0;'>{origen_txt}</span>",
                            unsafe_allow_html=True,
                        )
                        fc2.markdown(
                            f"<span class='mono' style='font-weight:600;color:#F4F4F0;'>{ui.fmt_ars(frow['monto_estimado_mes'])}</span>",
                            unsafe_allow_html=True,
                        )
                        if fc3.button("Editar", key=f"ed_ini_fijo_{int(frow['recurrente_id'])}", use_container_width=True):
                            st.session_state["fijo_a_editar"] = {
                                "id": int(frow["recurrente_id"]),
                                "nombre": frow["nombre"],
                                "categoria": frow["categoria"],
                                "medio_pago": frow["medio_pago"],
                                "monto_estimado": float(frow["monto_declarado"]),
                                "dia_vencimiento": int(frow["dia_vencimiento"]),
                                "activo": True,
                            }
                            st.rerun()
                        if fc4.button("Pagué", key=f"pagar_fijo_{int(frow['recurrente_id'])}", use_container_width=True):
                            st.session_state["fijo_a_pagar"] = frow.to_dict()
                            st.rerun()
                else:
                    st.caption(
                        f"Los {pagados_cnt} compromisos fijos del mes figuran pagados. Podés editarlos desde Movimientos → Gastos fijos."
                    )
            else:
                st.caption("Cargá alquiler, servicios o suscripciones para reservarlos automáticamente cada mes.")

        if not rachas_df.empty:
            r = rachas_df.iloc[0]
            cur_dias = int(r["racha_actual_dias"])
            cur_in3 = int(r["innecesarios_ultimos_3d"]) if "innecesarios_ultimos_3d" in r else 0
            ui.render_streak_card(
                racha_actual=cur_dias,
                mejor_racha=int(r["mejor_racha_dias"]),
                inicio_mejor=r["inicio_mejor_racha"],
                fin_mejor=r["fin_mejor_racha"],
                ultimo_prescindible=r["ultimo_gasto_prescindible"],
                innecesarios_3d=cur_in3,
            )
        else:
            cur_dias = 0
            ui.render_streak_card(0, 0, innecesarios_3d=0)

        # Detecta subida de nivel de racha para disparar celebración estilo Duolingo con Tincho.
        cur_tier = ui.streak_tier_info(cur_dias)
        prev_tracker = st.session_state.get("streak_tracker")
        if prev_tracker and prev_tracker.get("usuario_id") == usuario_id:
            if (
                cur_tier["rank"] > int(prev_tracker.get("tier_rank", 0))
                and int(st.session_state.get("tour_stage", 0)) == 0
                and not st.session_state.get("tincho_pending_check")
                and not st.session_state.get("streak_stage_event")
            ):
                st.session_state["streak_stage_event"] = {
                    "id": int(time.time() * 1000),
                    "type": "level_up",
                    "dias": cur_dias,
                    "nivel": cur_tier["nivel"],
                    "outer": cur_tier["outer"],
                    "inner": cur_tier["inner"],
                    "glow": cur_tier["glow"],
                    "text": (
                        f"¡Bien ahí! Alcanzaste {cur_dias} {'día' if cur_dias == 1 else 'días'} "
                        f"y subiste a {cur_tier['nivel']}. ¡A seguir cuidando esa llama!"
                    ),
                }
        st.session_state["streak_tracker"] = {
            "usuario_id": usuario_id,
            "tier_rank": cur_tier["rank"],
            "dias": cur_dias,
        }

        col_movs, col_lim = st.columns([0.62, 0.38])
        with col_movs:
            st.markdown(
                '<div style="font-size:0.98rem;font-weight:700;color:#F4F4F0;margin-bottom:8px;">Últimos gastos</div>',
                unsafe_allow_html=True,
            )
            if not horas_df.empty:
                ui.render_recent_expenses_list(horas_df.head(6))
            else:
                st.markdown(
                    '<div data-tour-target="ultimos" style="background:#16191D;border:1px solid #242930;'
                    'border-radius:10px;padding:16px;color:#8E95A0;font-size:0.9rem;">'
                    "Todavía no registraste gastos. Usá <strong>+ Nuevo gasto</strong> arriba o importá un CSV en Movimientos."
                    "</div>",
                    unsafe_allow_html=True,
                )

        with col_lim:
            st.markdown(
                '<div style="font-size:0.98rem;font-weight:700;color:#F4F4F0;margin-bottom:8px;">Límites del mes</div>',
                unsafe_allow_html=True,
            )
            if not presup_df.empty:
                with st.container(border=True):
                    for _, row in presup_df.iterrows():
                        pct = float(row["pct_consumido"])
                        restante = float(row["monto_restante"])
                        estado = row["estado_alerta"]
                        dot_color = "#EF4444" if estado == "EXCEDIDO" else ("#F59E0B" if estado == "PROXIMO_AL_LIMITE" else "#10B981")
                        nota = (
                            f"Pasado por {ui.fmt_ars(abs(restante))}"
                            if restante < 0
                            else f"Quedan {ui.fmt_ars(restante)}"
                        )
                        st.markdown(
                            f"<div style='display:flex;justify-content:space-between;align-items:center;font-size:0.86rem;margin-bottom:2px;'>"
                            f"<span><span class='status-dot' style='background:{dot_color};'></span><strong>{row['categoria']}</strong></span>"
                            f"<span class='mono' style='color:#9CA3AF;font-size:0.8rem;'>{nota}</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                        st.progress(min(pct / 100.0, 1.0))
            else:
                with st.container(border=True):
                    st.write("Sin límites definidos todavía. Podés crearlos en Movimientos → Ajustes.")

        tour_stage = int(st.session_state.get("tour_stage", 0))
        if not dialog_abierto and tour_stage in (1, 2, 3):
            start_map = {1: 0, 2: 2, 3: 4}
            ultimo_info = None
            if not horas_df.empty:
                u0 = horas_df.iloc[0]
                det_txt = (
                    str(u0["descripcion"]).strip()
                    if pd.notna(u0["descripcion"]) and str(u0["descripcion"]).strip()
                    else str(u0["categoria"])
                )
                ultimo_info = {
                    "detalle": det_txt,
                    "monto": ui.fmt_ars(u0["monto"]),
                    "horas": ui.fmt_horas(u0["horas_trabajo"]),
                }
            ui.inject_spotlight_tour(
                usuario_nombre=usuario_nombre,
                start_step=start_map[tour_stage],
                run_id=int(st.session_state.get("tour_run_id", 1)),
                ultimo_gasto_info=ultimo_info,
            )
            tour_renderizado = True
            if tour_stage == 3:
                st.session_state["tour_stage"] = 0

    elif modo == "Estadísticas":
        st_izq, st_der = st.columns([0.80, 0.20], vertical_alignment="center")
        with st_izq:
            st.markdown(
                f'<h2 style="margin:0;font-weight:700;color:#F4F4F0;letter-spacing:-0.02em;">Estadísticas</h2>',
                unsafe_allow_html=True,
            )
        with st_der:
            with st.popover("Filtros", use_container_width=True):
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
                    if not real_df.empty:
                        ult = real_df.iloc[-1]
                        if pd.notna(ult["variacion_real_pct"]):
                            dir_txt = "más" if ult["variacion_real_pct"] > 0 else "menos"
                            insight_ipc = (
                                f"Ajustado por IPC oficial del INDEC, el último mes consumiste "
                                f"{abs(ult['variacion_real_pct']):.1f}% {dir_txt} que el mes anterior."
                            )
                        else:
                            insight_ipc = "Compara lo que pagaste cada mes llevado a precios de hoy con IPC del INDEC."
                        ui.render_chart_header("¿Gastaste más o solo subieron los precios?", insight_ipc)
                        st.plotly_chart(
                            charts.chart_real_vs_nominal(real_df),
                            use_container_width=True,
                            config=charts.PLOTLY_CONFIG,
                        )
                    else:
                        ui.render_chart_header("¿Gastaste más o solo subieron los precios?", "Ajuste automático con IPC oficial del INDEC.")
                        st.info("Sin gastos en este período.")

            with c_der:
                with st.container(border=True):
                    if not fijos_df.empty and pd.notna(fijos_df.iloc[-1]["pct_fijos_ingreso"]):
                        pct_f = float(fijos_df.iloc[-1]["pct_fijos_ingreso"])
                        insight_fv = f"El último mes el {pct_f:.0f}% de tu ingreso ya estaba comprometido en gastos fijos."
                    else:
                        insight_fv = "Tus compromisos fijos frente a tus gastos variables y tu ingreso mensual."
                    ui.render_chart_header("¿Cuánto se va en fijos y cuánto queda libre?", insight_fv)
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
                        f"Último mes: {ui.fmt_ars(mes_reciente_h)} en gastos hormiga "
                        f"(al año sumarían {ui.fmt_ars(mes_reciente_h * 12)})."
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
                    dow_df = est_df[est_df["dimension"] == "dia_semana"] if not est_df.empty else pd.DataFrame()
                    if not dow_df.empty:
                        pico = dow_df.loc[dow_df["gasto_promedio_diario"].idxmax()]
                        insight_dow = f"Tu día de mayor gasto variable es el {pico['etiqueta']} ({ui.fmt_ars(pico['gasto_promedio_diario'])}/día)."
                        ui.render_chart_header("¿Qué días de la semana gastás más?", insight_dow)
                        st.plotly_chart(
                            charts.chart_dia_semana(dow_df),
                            use_container_width=True,
                            config=charts.PLOTLY_CONFIG,
                        )
                    else:
                        ui.render_chart_header("¿Qué días de la semana gastás más?", "Promedio de gasto variable por día.")
                        st.info("Sin datos suficientes todavía.")

            with c2:
                with st.container(border=True):
                    mom_df = est_df[est_df["dimension"] == "momento_mes"] if not est_df.empty else pd.DataFrame()
                    if not mom_df.empty:
                        post = mom_df[mom_df["orden"] == 1]["gasto_promedio_diario"]
                        ult_s = mom_df[mom_df["orden"] == 3]["gasto_promedio_diario"]
                        if not post.empty and not ult_s.empty and float(ult_s.iloc[0]) > 0:
                            ratio = float(post.iloc[0]) / float(ult_s.iloc[0])
                            insight_mom = f"En la semana posterior al cobro gastás {ratio:.1f}x por día frente a la última semana."
                        else:
                            insight_mom = "Compara tu ritmo de gasto apenas cobrás frente al cierre del mes."
                        ui.render_chart_header("¿Cuándo gastás más en el mes?", insight_mom)
                        st.plotly_chart(
                            charts.chart_momento_mes(mom_df),
                            use_container_width=True,
                            config=charts.PLOTLY_CONFIG,
                        )
                    else:
                        ui.render_chart_header("¿Cuándo gastás más en el mes?", "Semana posterior al cobro vs. cierre del mes.")
                        st.info("Sin datos suficientes todavía.")

        with tab_horas:
            horas_df = repo.get_costo_horas_trabajo(usuario_id, fecha_desde, fecha_hasta)
            anom_df = repo.get_gastos_anomalos(usuario_id, fecha_desde, fecha_hasta, umbral_z)
            if not horas_df.empty and cats_seleccionadas:
                horas_df = horas_df[horas_df["categoria"].isin(cats_seleccionadas)]
            if not anom_df.empty and cats_seleccionadas:
                anom_df = anom_df[anom_df["categoria"].isin(cats_seleccionadas)]

            with st.container(border=True):
                if not horas_df.empty:
                    tot_h = float(horas_df["horas_trabajo"].dropna().sum())
                    insight_h = f"En este período destinaste {ui.fmt_horas(tot_h)} ({tot_h / 8.0:.1f} jornadas de 8 h) a tus gastos."
                    ui.render_chart_header("¿Cuántas horas de tu trabajo costó cada rubro?", insight_h)
                    if horas_df["es_estimado"].any():
                        mes_ref = pd.to_datetime(
                            horas_df[horas_df["es_estimado"]]["mes_ingreso_referencia"].iloc[0]
                        ).strftime("%m/%Y")
                        vh_ref = float(horas_df[horas_df["es_estimado"]]["valor_hora_aplicado"].iloc[0])
                        st.info(
                            f"Todavía no cargaste tu ingreso del último mes; usamos tu valor hora de {mes_ref} ({ui.fmt_ars(vh_ref)}/h)."
                        )

                    por_cat = horas_df.groupby("categoria", as_index=False)["horas_trabajo"].sum()
                    st.plotly_chart(
                        charts.chart_horas_por_rubro(por_cat),
                        use_container_width=True,
                        config=charts.PLOTLY_CONFIG,
                    )
                else:
                    ui.render_chart_header("¿Cuántas horas de tu trabajo costó cada rubro?", "Cada compra traducida a tu tiempo trabajado.")
                    st.info("No hay gastos para mostrar con los filtros elegidos.")

            with st.container(border=True):
                ui.render_chart_header(
                    "Compras fuera de lo común",
                    "Gastos que superan ampliamente tu promedio habitual dentro del mismo rubro.",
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
        mv_l, mv_r = st.columns([0.44, 0.56], vertical_alignment="center")
        with mv_l:
            st.markdown(
                '<h2 style="margin:0;font-weight:700;color:#F4F4F0;letter-spacing:-0.02em;">Movimientos</h2>',
                unsafe_allow_html=True,
            )
        with mv_r:
            a1, a2, a3 = st.columns(3)
            if a1.button("+ Nuevo gasto", type="primary", use_container_width=True):
                st.session_state["abrir_nuevo_gasto"] = True
                st.rerun()
            if a2.button("+ Ingreso", use_container_width=True):
                st.session_state["abrir_nuevo_ingreso"] = True
                st.rerun()
            if a3.button("Importar CSV", use_container_width=True):
                st.session_state["abrir_importar_csv"] = True
                st.rerun()

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

        sub_opts = ["Historial", "Gastos fijos", "Ajustes"]
        sub_act = st.session_state.get("mov_subvista", "Historial")
        if sub_act not in sub_opts:
            sub_act = "Historial"
        sub_sel = st.segmented_control(
            "Sección de movimientos",
            options=sub_opts,
            default=sub_act,
            selection_mode="single",
            label_visibility="collapsed",
            key=f"mov_sub_{sub_act}",
        )
        if sub_sel is not None and sub_sel != sub_act:
            st.session_state["mov_subvista"] = sub_sel
            st.rerun()
        sub_act = sub_act

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

        if sub_act == "Historial":
            hist_df = repo.get_historial_movimientos(usuario_id, limite=150)
            f1, f2 = st.columns([0.68, 0.32])
            busq = f1.text_input("Buscar por rubro o detalle", placeholder="Buscar rubro o detalle...", label_visibility="collapsed")
            tipo_fil = f2.segmented_control(
                "Tipo",
                options=["Todos", "Gastos", "Ingresos"],
                default="Todos",
                label_visibility="collapsed",
            )
            if not hist_df.empty:
                df_show = hist_df.copy()
                if tipo_fil == "Gastos":
                    df_show = df_show[df_show["tipo_mov"] == "gasto"]
                elif tipo_fil == "Ingresos":
                    df_show = df_show[df_show["tipo_mov"] == "ingreso"]
                if busq.strip():
                    q = busq.strip().lower()
                    mask = (
                        df_show["rubro"].str.lower().str.contains(q, na=False)
                        | df_show["detalle"].str.lower().str.contains(q, na=False)
                    )
                    df_show = df_show[mask]
                if not df_show.empty:
                    ui.render_movimientos_feed(df_show.head(40))
                else:
                    st.info("No hay movimientos que coincidan con ese filtro.")
            else:
                st.info("Todavía no tenés movimientos registrados.")

        elif sub_act == "Gastos fijos":
            ff_l, ff_r = st.columns([0.74, 0.26], vertical_alignment="center")
            ff_l.caption("Tocá Editar en cualquier compromiso para cambiar su monto, día de vencimiento o pausarlo.")
            if ff_r.button("+ Agregar fijo", type="primary", key="mov_add_fijo", use_container_width=True):
                st.session_state["abrir_nuevo_fijo"] = True
                st.rerun()

            todos_fijos = repo.get_todos_fijos_recurrentes(usuario_id)
            if not todos_fijos.empty:
                activos = todos_fijos[todos_fijos["activo"]]
                pausados = todos_fijos[~todos_fijos["activo"]]

                if not activos.empty:
                    total_act = float(activos["monto_estimado"].sum())
                    st.markdown(
                        f"<div style='font-size:0.9rem;font-weight:700;color:#F4F4F0;margin:8px 0;'>"
                        f"Activos ({len(activos)}) · <span class='mono' style='color:#34D399;'>{ui.fmt_ars(total_act)}/mes</span></div>",
                        unsafe_allow_html=True,
                    )
                    with st.container(border=True):
                        for _, row in activos.iterrows():
                            r1, r2, r3 = st.columns([0.58, 0.24, 0.18], vertical_alignment="center")
                            r1.markdown(
                                f"**{row['nombre']}**  \n"
                                f"<span style='font-size:0.78rem;color:#8E95A0;'>{row['categoria']} · {row['medio_pago']} · día {int(row['dia_vencimiento'])}</span>",
                                unsafe_allow_html=True,
                            )
                            r2.markdown(
                                f"<span class='mono' style='font-weight:600;color:#F4F4F0;'>{ui.fmt_ars(row['monto_estimado'])}</span>",
                                unsafe_allow_html=True,
                            )
                            if r3.button("Editar", key=f"ed_fijo_{int(row['id'])}", use_container_width=True):
                                st.session_state["fijo_a_editar"] = row.to_dict()
                                st.rerun()

                if not pausados.empty:
                    st.markdown(f"#### Pausados ({len(pausados)})")
                    with st.container(border=True):
                        for _, row in pausados.iterrows():
                            r1, r2, r3 = st.columns([0.58, 0.24, 0.18], vertical_alignment="center")
                            r1.markdown(
                                f"<span style='color:#8E95A0;'>{row['nombre']} ({row['categoria']})</span>",
                                unsafe_allow_html=True,
                            )
                            r2.caption(ui.fmt_ars(row["monto_estimado"]))
                            if r3.button("Reactivar", key=f"react_fijo_{int(row['id'])}", use_container_width=True):
                                repo.toggle_fijo_recurrente(int(row["id"]), True)
                                st.rerun()
            else:
                st.info("Todavía no configuraste gastos fijos. Tocá + Agregar fijo para cargar alquiler, servicios o suscripciones.")

        else:
            aj_col1, aj_col2 = st.columns(2)
            with aj_col1:
                with st.container(border=True):
                    st.markdown("#### Inflación oficial (INDEC)")
                    st.caption("Sincronizada automáticamente desde datos.gob.ar (IPC Nivel General Nacional).")
                    if st.button("Actualizar IPC ahora", use_container_width=True):
                        _auto_sync_ipc.clear()
                        n_sync, msg_sync = ipc_sync.sync_ipc_desde_indec()
                        if n_sync > 0:
                            st.success(msg_sync)
                            st.rerun()
                        else:
                            st.error(msg_sync)

                    st.dataframe(
                        repo.get_ipc_mensual().head(8).rename(
                            columns={"mes": "Mes", "indice": "Índice", "variacion_mensual_pct": "Var. %", "fuente": "Fuente"}
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                    with st.expander("Carga manual (respaldo offline)"):
                        with st.form("form_ipc_manual", clear_on_submit=True):
                            ipc_mes = st.date_input("Mes", value=date.today().replace(day=1))
                            ipc_ind_txt = st.text_input("Índice nivel general", placeholder="Ej. 12785.9321")
                            if st.form_submit_button("Guardar valor manual"):
                                ipc_ind = ui.parse_monto_libre(ipc_ind_txt)
                                if ipc_ind is None:
                                    st.error("Ingresá un valor numérico válido.")
                                else:
                                    repo.upsert_ipc(ipc_mes, ipc_ind, "Manual")
                                    st.success("IPC actualizado.")
                                    st.rerun()

            with aj_col2:
                with st.container(border=True):
                    st.markdown("#### Límites mensuales por rubro")
                    with st.form("form_presup", clear_on_submit=True):
                        pr_cat_map = {r["nombre"]: int(r["id"]) for _, r in cats_activas.iterrows()}
                        pr_cat = st.selectbox("Rubro", list(pr_cat_map.keys()))
                        pr_mes = st.date_input("Mes", value=mes_actual)
                        pr_tope_txt = st.text_input("Tope mensual (ARS)", placeholder="Ej. 150.000")
                        if st.form_submit_button("Guardar límite", type="primary"):
                            pr_tope = ui.parse_monto_libre(pr_tope_txt)
                            if pr_tope is None:
                                st.error("Ingresá un monto tope válido.")
                            else:
                                repo.upsert_presupuesto(usuario_id, pr_cat_map[pr_cat], pr_mes, pr_tope)
                                st.session_state["sound_event"] = "success"
                                st.success("Límite guardado.")
                                st.rerun()

                with st.container(border=True):
                    st.markdown("#### Rubros")
                    with st.form("form_nueva_cat", clear_on_submit=True):
                        c_nom = st.text_input("Nuevo rubro", placeholder="Ej. Mascotas")
                        c_tipo = st.selectbox("Tipo", ["variable", "fijo"])
                        c_presc = st.checkbox("Cuenta como prescindible (para la racha)", value=True)
                        if st.form_submit_button("Crear rubro"):
                            try:
                                repo.create_categoria(c_nom, c_tipo, c_presc)
                                st.session_state["sound_event"] = "success"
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
                    if st.button("Cambiar estado del rubro"):
                        cid, activa_actual = cat_toggle_map[cat_sel]
                        repo.toggle_categoria(cid, not activa_actual)
                        st.rerun()

    # Despachador unificado de Tincho y celebraciones de racha (sin solaparse con modales ni tour).
    sonidos_mute = bool(st.session_state.get("sonidos_silenciados", False))
    if not dialog_abierto and not tour_renderizado:
        stage_ev = st.session_state.pop("streak_stage_event", None)
        if stage_ev:
            st.session_state.pop("tincho_toast", None)
            tincho.render_streak_stage_overlay(
                event_type=stage_ev["type"],
                racha_dias=stage_ev["dias"],
                nivel_nombre=stage_ev["nivel"],
                color_outer=stage_ev["outer"],
                color_inner=stage_ev["inner"],
                glow=stage_ev["glow"],
                tincho_text=stage_ev["text"],
                muted=sonidos_mute,
                event_id=stage_ev["id"],
            )
        elif st.session_state.get("tincho_pending_check"):
            chk = st.session_state["tincho_pending_check"]
            tincho.render_tincho_toast(
                text=f"Che, ese gasto de {ui.fmt_ars(chk['monto'])} ({chk['detalle']}) entra como gasto hormiga. ¿Era realmente necesario?",
                mood="ask",
                hide_ms=0,
                muted=sonidos_mute,
                badge=f"Hormiga · {ui.fmt_ars(chk['monto'])}",
                actions=[
                    {"label": "Sí, era necesario", "kind": "primary", "targetLabel": "TINCHO_ACT_SI"},
                    {"label": "No, era evitable", "kind": "warn", "targetLabel": "TINCHO_ACT_NO"},
                ],
                event_id=chk["id"],
            )
        elif st.session_state.get("tincho_toast"):
            toast = st.session_state.pop("tincho_toast")
            tincho.render_tincho_toast(
                text=toast["text"],
                mood=toast.get("mood", "ask"),
                hide_ms=8500,
                muted=sonidos_mute,
                badge=toast.get("badge"),
                event_id=toast["id"],
            )


if __name__ == "__main__":
    main()
