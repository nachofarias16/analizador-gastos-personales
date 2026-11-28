import pandas as pd
import streamlit as st


def fmt_ars(valor: float | None, decimales: int = 0) -> str:
    if valor is None or pd.isna(valor):
        return "-"
    signo = "-" if valor < 0 else ""
    texto = f"{abs(valor):,.{decimales}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{signo}$ {texto}"


def fmt_horas(horas: float | None) -> str:
    if horas is None or pd.isna(horas):
        return "-"
    total_min = int(round(float(horas) * 60))
    h, m = divmod(total_min, 60)
    if h == 0:
        return f"{m} min"
    if m == 0:
        return f"{h} h"
    return f"{h} h {m:02d} min"


def render_section_header(titulo: str, ayuda_titulo: str, ayuda_texto: str) -> None:
    col_t, col_q = st.columns([0.93, 0.07], vertical_alignment="center")
    with col_t:
        st.subheader(titulo)
    with col_q:
        with st.popover("?"):
            st.markdown(f"**{ayuda_titulo}**")
            st.markdown(ayuda_texto)


def _streak_tier(dias: int) -> dict:
    if dias <= 0:
        return {
            "nivel": "Sin racha activa",
            "mensaje": "Hoy arrancás de cero. Cada día sin gastos prescindibles prende la llama.",
            "outer": "#64748B",
            "inner": "#94A3B8",
            "glow": "rgba(100,116,139,0.18)",
            "size": 44,
            "next_target": 1,
            "next_label": "1 día para prender tu primera chispa",
            "base": 0,
        }
    if dias < 3:
        return {
            "nivel": "Chispa inicial",
            "mensaje": "Ya arrancaste. Seguí evitando compras prescindibles para agrandar la llama.",
            "outer": "#F59E0B",
            "inner": "#FDE68A",
            "glow": "rgba(245,158,11,0.28)",
            "size": 52,
            "next_target": 3,
            "next_label": f"Faltan {3 - dias} días para pasar a llama naranja",
            "base": 0,
        }
    if dias < 7:
        return {
            "nivel": "Llama en marcha",
            "mensaje": "Buen ritmo. Estás construyendo el hábito de frenar gastos evitables.",
            "outer": "#F97316",
            "inner": "#FED7AA",
            "glow": "rgba(249,115,22,0.34)",
            "size": 60,
            "next_target": 7,
            "next_label": f"Faltan {7 - dias} días para la llama roja (1 semana)",
            "base": 3,
        }
    if dias < 14:
        return {
            "nivel": "Racha semanal",
            "mensaje": "Más de una semana firme sin gastos prescindibles.",
            "outer": "#EF4444",
            "inner": "#FECACA",
            "glow": "rgba(239,68,68,0.38)",
            "size": 68,
            "next_target": 14,
            "next_label": f"Faltan {14 - dias} días para la llama violeta (2 semanas)",
            "base": 7,
        }
    if dias < 30:
        return {
            "nivel": "Racha avanzada",
            "mensaje": "Más de dos semanas cuidando tu plata al máximo.",
            "outer": "#A855F7",
            "inner": "#F5D0FE",
            "glow": "rgba(168,85,247,0.42)",
            "size": 74,
            "next_target": 30,
            "next_label": f"Faltan {30 - dias} días para la llama azul (1 mes)",
            "base": 14,
        }
    return {
        "nivel": "Llama azul (1 mes+)",
        "mensaje": "Nivel máximo alcanzado. Llevás un mes o más sin gastos prescindibles.",
        "outer": "#06B6D4",
        "inner": "#CFFAFE",
        "glow": "rgba(6,182,212,0.45)",
        "size": 82,
        "next_target": dias,
        "next_label": "Nivel máximo desbloqueado",
        "base": 30,
    }


def _flame_svg(size: int, outer: str, inner: str, glow: str) -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 64 64" fill="none" '
        f'style="filter: drop-shadow(0 0 12px {glow}); flex-shrink: 0;">'
        f'<path d="M33 4C33 4 49 17 49 35C49 47 41 58 32 58C21 58 15 48 15 37'
        f'C15 28 21 21 24 18C24 23 26 26 28 26C26 17 33 4 33 4Z" fill="{outer}"/>'
        f'<path d="M33 22C33 22 42 30 42 40C42 48 37 54 32 54C26 54 22 48 22 41'
        f'C22 36 26 31 28 29C28 32 29 34 31 34C30 29 33 22 33 22Z" fill="{inner}"/>'
        f"</svg>"
    )


def render_streak_card(
    racha_actual: int,
    mejor_racha: int,
    inicio_mejor=None,
    fin_mejor=None,
    ultimo_prescindible=None,
) -> None:
    tier = _streak_tier(racha_actual)
    svg = _flame_svg(tier["size"], tier["outer"], tier["inner"], tier["glow"])
    span = max(tier["next_target"] - tier["base"], 1)
    progreso = 100 if racha_actual >= 30 else int(min(max((racha_actual - tier["base"]) / span, 0), 1) * 100)

    record_str = f"{mejor_racha} días"
    if inicio_mejor and fin_mejor:
        record_str += f" ({inicio_mejor} al {fin_mejor})"
    ultimo_str = str(ultimo_prescindible) if ultimo_prescindible else "Ninguno en el período"

    html = f"""
    <div style="
        background: linear-gradient(135deg, rgba(30,41,59,0.95), rgba(15,23,42,0.98));
        border: 1px solid {tier['outer']};
        box-shadow: 0 0 24px {tier['glow']};
        border-radius: 16px;
        padding: 20px 24px;
        display: flex;
        align-items: center;
        gap: 22px;
        margin-bottom: 14px;
    ">
        <div style="display:flex; align-items:center; justify-content:center; min-width:84px;">
            {svg}
        </div>
        <div style="flex: 1;">
            <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                <span style="font-size: 1.75rem; font-weight: 700; color: #F8FAFC;">
                    {racha_actual} {'día' if racha_actual == 1 else 'días'} sin gastos prescindibles
                </span>
                <span style="
                    background: {tier['glow']};
                    color: {tier['inner']};
                    border: 1px solid {tier['outer']};
                    border-radius: 999px;
                    padding: 2px 10px;
                    font-size: 0.78rem;
                    font-weight: 600;
                ">{tier['nivel']}</span>
            </div>
            <p style="margin: 6px 0 10px 0; color: #CBD5E1; font-size: 0.94rem;">
                {tier['mensaje']}
            </p>
            <div style="background: rgba(148,163,184,0.2); border-radius: 999px; height: 8px; overflow: hidden; margin-bottom: 8px;">
                <div style="width: {progreso}%; height: 100%; background: {tier['outer']}; border-radius: 999px;"></div>
            </div>
            <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; font-size: 0.82rem; color: #94A3B8;">
                <span>{tier['next_label']}</span>
                <span>Mejor racha: <strong style="color:#E2E8F0;">{record_str}</strong> · Último prescindible: {ultimo_str}</span>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_onboarding(usuarios_df: pd.DataFrame, on_crear, on_elegir_demo) -> None:
    st.markdown(
        """
        <div style="max-width: 760px; margin: 0 auto 12px auto;">
            <h1 style="margin-bottom: 4px;">Configurá tu perfil</h1>
            <p style="color: #94A3B8; font-size: 1.02rem; margin-top: 0;">
                Con 3 datos simples adaptamos todas las métricas a tu realidad: cuánto vale tu tiempo,
                qué cuenta como gasto hormiga para tu bolsillo y cómo proteger tu mes.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    _, col_centro, _ = st.columns([0.12, 0.76, 0.12])
    with col_centro:
        with st.container(border=True):
            st.markdown("### 1. ¿Cómo querés que te llamemos?")
            nombre = st.text_input(
                "Tu nombre",
                placeholder="Ej. Nacho",
                label_visibility="collapsed",
            )

            st.markdown("### 2. Tu ingreso y tus horas de trabajo")
            c1, c2 = st.columns(2)
            sueldo = c1.number_input(
                "¿Cuánto cobrás por mes aprox.? (ARS)",
                min_value=50000.0,
                max_value=50000000.0,
                value=1500000.0,
                step=50000.0,
            )
            horas_semana = c2.number_input(
                "¿Cuántas horas trabajás por semana?",
                min_value=5.0,
                max_value=100.0,
                value=40.0,
                step=1.0,
            )

            horas_mes = round(horas_semana * 4.33, 1)
            valor_hora = sueldo / horas_mes if horas_mes > 0 else 0
            st.info(
                f"Trabajás aproximadamente **{horas_mes:.0f} horas por mes** "
                f"→ cada hora de tu trabajo vale **{fmt_ars(valor_hora)}**."
            )

            h_col, q_col = st.columns([0.9, 0.1], vertical_alignment="center")
            with h_col:
                st.markdown("### 3. ¿Hasta qué monto considerás un gasto hormiga?")
            with q_col:
                with st.popover("?"):
                    st.markdown("**¿Qué es el gasto hormiga y por qué conviene frenarlo?**")
                    st.markdown(
                        "Son compras chicas y repetidas que parecen inofensivas en el momento "
                        "(cafés al paso, kiosco, delivery, snacks). Como cada compra cuesta poco, "
                        "casi no se sienten en el día a día, pero sumadas al mes y al año pueden "
                        "comerse más de un sueldo entero sin darte cuenta.\n\n"
                        "Lo definimos como un **porcentaje de tu sueldo** (por defecto **2%**) para que "
                        "el criterio no quede viejo con la inflación y se adapte a tu ingreso."
                    )

            hormiga_pct = st.slider(
                "Porcentaje de tu sueldo por compra",
                min_value=0.5,
                max_value=5.0,
                value=2.0,
                step=0.25,
                format="%.2f%%",
            )
            tope_pesos = sueldo * (hormiga_pct / 100.0)
            st.success(
                f"Con el **{hormiga_pct:.2f}%** de tu sueldo, cualquier compra prescindible repetida de "
                f"**{fmt_ars(tope_pesos)} o menos** se marcará como gasto hormiga."
            )

            b1, b2 = st.columns([0.6, 0.4])
            if b1.button("Guardar mi perfil y empezar", type="primary", use_container_width=True):
                if not nombre.strip():
                    st.error("Ingresá tu nombre para guardar el perfil.")
                else:
                    on_crear(nombre.strip(), sueldo, horas_semana, hormiga_pct)

            if not usuarios_df.empty:
                st.divider()
                st.caption("¿Querés explorar primero con 6 meses de datos de ejemplo?")
                demo_cols = st.columns(min(len(usuarios_df), 3))
                for idx, (_, row) in enumerate(usuarios_df.head(3).iterrows()):
                    if demo_cols[idx].button(
                        f"Entrar como {row['nombre']}",
                        key=f"demo_btn_{int(row['id'])}",
                        use_container_width=True,
                    ):
                        on_elegir_demo(int(row["id"]))
