from datetime import date
import re
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


PLANTILLAS_FIJOS = [
    {"nombre": "Alquiler", "categoria": "Alquiler", "prescindible": False, "dia": 5},
    {"nombre": "Expensas", "categoria": "Expensas y servicios", "prescindible": False, "dia": 7},
    {"nombre": "Luz", "categoria": "Expensas y servicios", "prescindible": False, "dia": 10},
    {"nombre": "Gas", "categoria": "Expensas y servicios", "prescindible": False, "dia": 12},
    {"nombre": "Agua", "categoria": "Expensas y servicios", "prescindible": False, "dia": 12},
    {"nombre": "Internet y celular", "categoria": "Internet y celular", "prescindible": False, "dia": 8},
    {"nombre": "Gimnasio", "categoria": "Gimnasio", "prescindible": True, "dia": 5},
    {"nombre": "Streaming y suscripciones", "categoria": "Streaming y suscripciones", "prescindible": True, "dia": 3},
    {"nombre": "Cuota del colegio", "categoria": "Educación", "prescindible": False, "dia": 10},
    {"nombre": "Otro gasto fijo...", "categoria": "", "prescindible": False, "dia": 10},
]


def fmt_ars(valor: float | None, decimales: int = 0) -> str:
    if valor is None or pd.isna(valor):
        return "-"
    signo = "-" if valor < 0 else ""
    texto = f"{abs(valor):,.{decimales}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{signo}$ {texto}"


def fmt_miles(valor: float) -> str:
    if float(valor).is_integer():
        return f"{int(valor):,}".replace(",", ".")
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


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


def parse_monto_libre(texto: str) -> float | None:
    limpio = texto.strip().replace("$", "").replace(" ", "")
    if not limpio:
        return None
    if "," in limpio and "." in limpio:
        limpio = limpio.replace(".", "").replace(",", ".")
    elif "." in limpio:
        partes = limpio.split(".")
        if all(len(p) == 3 for p in partes[1:]):
            limpio = "".join(partes)
    elif "," in limpio:
        limpio = limpio.replace(",", ".")
    if not re.match(r"^\d+(\.\d+)?$", limpio):
        return None
    valor = float(limpio)
    return valor if valor > 0 else None


def inject_live_thousands_formatter() -> None:
    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            const nativeSetter = Object.getOwnPropertyDescriptor(
                window.parent.HTMLInputElement.prototype, "value"
            ).set;

            function formatDigits(raw) {
                const digits = raw.replace(/\\D/g, "");
                if (!digits) return "";
                return digits.replace(/\\B(?=(\\d{3})+(?!\\d))/g, ".");
            }

            function bindInputs() {
                const inputs = doc.querySelectorAll(
                    'input[placeholder*="1.500.000"], input[placeholder*="450.000"], input[placeholder*="15.000"], input[placeholder*="150.000"]'
                );
                inputs.forEach((el) => {
                    if (el.dataset.milesBound === "1") return;
                    el.dataset.milesBound = "1";
                    el.addEventListener("input", () => {
                        const prev = el.value;
                        const selEnd = el.selectionEnd || prev.length;
                        const digitsBefore = prev.slice(0, selEnd).replace(/\\D/g, "").length;
                        const formatted = formatDigits(prev);
                        if (formatted === prev) return;
                        nativeSetter.call(el, formatted);
                        el.dispatchEvent(new Event("input", { bubbles: true }));
                        let pos = 0, seen = 0;
                        while (pos < formatted.length && seen < digitsBefore) {
                            if (/\\d/.test(formatted[pos])) seen++;
                            pos++;
                        }
                        el.setSelectionRange(pos, pos);
                    });
                });
            }

            bindInputs();
            if (!window.parent.__milesObserver) {
                const obs = new MutationObserver(bindInputs);
                obs.observe(doc.body, { childList: true, subtree: true });
                window.parent.__milesObserver = obs;
            }
        })();
        </script>
        """,
        height=0,
    )


def render_hormiga_clickable_heading() -> None:
    st.markdown(
        """
        <style>
            details.hormiga-inline summary {
                list-style: none;
                cursor: pointer;
                font-size: 1.15rem;
                font-weight: 600;
                color: #F8FAFC;
                line-height: 1.45;
                margin-bottom: 6px;
            }
            details.hormiga-inline summary::-webkit-details-marker { display: none; }
            details.hormiga-inline .term-chip {
                color: #60A5FA;
                background: rgba(59, 130, 246, 0.14);
                border-bottom: 1.5px dashed #60A5FA;
                border-radius: 6px;
                padding: 1px 7px;
                transition: background 0.15s ease;
            }
            details.hormiga-inline summary:hover .term-chip {
                background: rgba(59, 130, 246, 0.28);
            }
            details.hormiga-inline .term-explanation {
                background: rgba(15, 23, 42, 0.85);
                border: 1px solid rgba(59, 130, 246, 0.35);
                border-radius: 10px;
                padding: 12px 14px;
                margin: 8px 0 12px 0;
                font-size: 0.88rem;
                color: #CBD5E1;
                line-height: 1.5;
            }
        </style>
        <details class="hormiga-inline">
            <summary>
                ¿Hasta qué monto considerás un <span class="term-chip">gasto hormiga</span>?
            </summary>
            <div class="term-explanation">
                <strong style="color:#F8FAFC;">¿Qué es y por qué conviene frenarlo?</strong><br>
                Son compras chicas y repetidas que parecen inofensivas (café al paso, kiosco, delivery).
                Cada una cuesta poco, pero sumadas todo el mes y el año pueden llevarse una gran parte de tu sueldo.<br><br>
                Viene en <strong>2% de tu ingreso</strong> para que no quede viejo con la inflación, pero podés ajustarlo abajo.
            </div>
        </details>
        """,
        unsafe_allow_html=True,
    )


def render_section_header(titulo: str, ayuda_titulo: str, ayuda_texto: str) -> None:
    col_t, col_q = st.columns([0.92, 0.08], vertical_alignment="center")
    with col_t:
        st.subheader(titulo)
    with col_q:
        with st.popover("?"):
            st.markdown(f"**{ayuda_titulo}**")
            st.markdown(ayuda_texto)


def render_hormiga_valor_card(monto_pesos: float, porcentaje: float) -> None:
    st.markdown(
        f"""
        <div style="
            background: rgba(30, 41, 59, 0.9);
            border: 1px solid rgba(59, 130, 246, 0.45);
            border-radius: 14px;
            padding: 18px 20px;
            text-align: center;
            margin: 8px 0 10px 0;
        ">
            <div style="font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.06em; color: #94A3B8;">
                Compras de hasta
            </div>
            <div style="font-size: 2.35rem; font-weight: 800; color: #F8FAFC; line-height: 1.15; margin: 4px 0;">
                {fmt_ars(monto_pesos)}
            </div>
            <div style="font-size: 0.85rem; color: #93C5FD;">
                {porcentaje:.2f}% de tu sueldo mensual
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_balance_hero(
    saldo_disponible: float | None,
    ingreso_mes: float,
    gastado_mes: float,
    fijos_pendientes: float = 0.0,
    saldo_proyectado: float | None = None,
    ingreso_estimado: bool = False,
) -> None:
    if saldo_disponible is None or ingreso_mes <= 0:
        titulo_monto = "Cargá tu ingreso del mes"
        sub = "Con tu ingreso registrado te mostramos cuánta plata te queda disponible para llegar a fin de mes."
        borde = "rgba(148,163,184,0.3)"
        color_monto = "#F8FAFC"
    elif saldo_disponible >= 0:
        titulo_monto = fmt_ars(saldo_disponible)
        sub = f"disponibles este mes · llevás gastados {fmt_ars(gastado_mes)} de {fmt_ars(ingreso_mes)}"
        if fijos_pendientes > 0:
            sub += f" · reservando {fmt_ars(fijos_pendientes)} en fijos pendientes"
        borde = "rgba(34,197,94,0.45)"
        color_monto = "#F8FAFC"
    else:
        titulo_monto = f"- {fmt_ars(abs(saldo_disponible))}"
        sub = f"gastaste {fmt_ars(gastado_mes)} frente a un ingreso de {fmt_ars(ingreso_mes)}"
        if fijos_pendientes > 0:
            sub += f" (más {fmt_ars(fijos_pendientes)} en fijos pendientes)"
        borde = "rgba(239,68,68,0.5)"
        color_monto = "#FCA5A5"

    linea_proy = ""
    if saldo_proyectado is not None and ingreso_mes > 0 and gastado_mes > 0:
        if saldo_proyectado >= 0:
            linea_proy = f"A este ritmo cerrarías el mes con <strong>{fmt_ars(saldo_proyectado)}</strong> a favor."
        else:
            linea_proy = f"A este ritmo te faltarían <strong>{fmt_ars(abs(saldo_proyectado))}</strong> para cubrir el cierre del mes."
        if ingreso_estimado:
            linea_proy += " (Estimado con tu ingreso del mes anterior)."

    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, rgba(30,41,59,0.92), rgba(15,23,42,0.98));
            border: 1px solid {borde};
            border-radius: 18px;
            padding: 26px 28px;
            margin-bottom: 16px;
        ">
            <div style="font-size: 0.85rem; color: #94A3B8; letter-spacing: 0.02em;">
                Plata disponible para llegar a fin de mes
            </div>
            <div style="font-size: 2.75rem; font-weight: 800; color: {color_monto}; line-height: 1.15; margin: 6px 0 8px 0;">
                {titulo_monto}
            </div>
            <div style="font-size: 0.96rem; color: #CBD5E1;">
                {sub}
            </div>
            {f'<div style="font-size: 0.88rem; color: #94A3B8; margin-top: 10px; padding-top: 10px; border-top: 1px solid rgba(148,163,184,0.15);">{linea_proy}</div>' if linea_proy else ''}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_recent_expenses_list(df: pd.DataFrame) -> None:
    items_html = []
    for _, row in df.iterrows():
        rubro = str(row["categoria"])
        detalle = str(row["descripcion"]) if pd.notna(row["descripcion"]) and str(row["descripcion"]).strip() else "Sin detalle"
        fecha_str = pd.to_datetime(row["fecha"]).strftime("%d/%m")
        monto_str = fmt_ars(row["monto"])
        horas_str = fmt_horas(row["horas_trabajo"])
        items_html.append(
            f'<div style="display:flex;justify-content:space-between;align-items:center;'
            f'padding:11px 14px;border-bottom:1px solid rgba(148,163,184,0.12);">'
            f'<div>'
            f'<div style="font-size:0.95rem;font-weight:600;color:#F8FAFC;">{rubro}</div>'
            f'<div style="font-size:0.8rem;color:#94A3B8;">{detalle} · {fecha_str}</div>'
            f'</div>'
            f'<div style="text-align:right;">'
            f'<div style="font-size:0.95rem;font-weight:700;color:#F8FAFC;">{monto_str}</div>'
            f'<div style="font-size:0.77rem;color:#93C5FD;">≈ {horas_str} de trabajo</div>'
            f'</div>'
            f'</div>'
        )
    st.markdown(
        '<div style="background:rgba(30,41,59,0.55);border:1px solid rgba(148,163,184,0.18);'
        'border-radius:14px;overflow:hidden;">'
        + "".join(items_html)
        + "</div>",
        unsafe_allow_html=True,
    )


def _streak_tier(dias: int) -> dict:
    if dias <= 0:
        return {
            "nivel": "Sin racha activa",
            "mensaje": "Cada día sin gastos prescindibles prende tu llama.",
            "outer": "#64748B",
            "inner": "#94A3B8",
            "glow": "rgba(100,116,139,0.18)",
            "size": 42,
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
            "size": 50,
            "next_target": 3,
            "next_label": f"Faltan {3 - dias} días para pasar a llama naranja",
            "base": 0,
        }
    if dias < 7:
        return {
            "nivel": "Llama en marcha",
            "mensaje": "Buen ritmo cuidando tus gastos evitables.",
            "outer": "#F97316",
            "inner": "#FED7AA",
            "glow": "rgba(249,115,22,0.34)",
            "size": 58,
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
            "size": 66,
            "next_target": 14,
            "next_label": f"Faltan {14 - dias} días para la llama azul (2 semanas)",
            "base": 7,
        }
    if dias < 30:
        return {
            "nivel": "Racha avanzada",
            "mensaje": "Más de dos semanas cuidando tu plata al máximo.",
            "outer": "#06B6D4",
            "inner": "#CFFAFE",
            "glow": "rgba(6,182,212,0.42)",
            "size": 72,
            "next_target": 30,
            "next_label": f"Faltan {30 - dias} días para la llama violeta (1 mes)",
            "base": 14,
        }
    return {
        "nivel": "Llama violeta (1 mes+)",
        "mensaje": "Nivel máximo alcanzado: un mes o más sin gastos prescindibles.",
        "outer": "#9333EA",
        "inner": "#F5D0FE",
        "glow": "rgba(147,51,234,0.48)",
        "size": 80,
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

    html = f"""
    <div style="
        background: rgba(30,41,59,0.72);
        border: 1px solid {tier['outer']};
        box-shadow: 0 0 18px {tier['glow']};
        border-radius: 16px;
        padding: 18px 22px;
        display: flex;
        align-items: center;
        gap: 20px;
        margin-bottom: 16px;
    ">
        <div style="display:flex; align-items:center; justify-content:center; min-width:80px;">
            {svg}
        </div>
        <div style="flex: 1;">
            <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                <span style="font-size: 1.45rem; font-weight: 700; color: #F8FAFC;">
                    {racha_actual} {'día' if racha_actual == 1 else 'días'} sin gastos prescindibles
                </span>
                <span style="
                    background: {tier['glow']};
                    color: {tier['inner']};
                    border: 1px solid {tier['outer']};
                    border-radius: 999px;
                    padding: 2px 10px;
                    font-size: 0.76rem;
                    font-weight: 600;
                ">{tier['nivel']}</span>
            </div>
            <p style="margin: 5px 0 9px 0; color: #CBD5E1; font-size: 0.9rem;">
                {tier['mensaje']}
            </p>
            <div style="background: rgba(148,163,184,0.2); border-radius: 999px; height: 7px; overflow: hidden; margin-bottom: 7px;">
                <div style="width: {progreso}%; height: 100%; background: {tier['outer']}; border-radius: 999px;"></div>
            </div>
            <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; font-size: 0.8rem; color: #94A3B8;">
                <span>{tier['next_label']}</span>
                <span>Mejor racha: <strong style="color:#E2E8F0;">{record_str}</strong></span>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def _render_step_dots(paso: int, total: int = 5) -> None:
    dots = "".join(
        f'<span style="display:inline-block;width:{22 if i == paso else 8}px;height:8px;'
        f'border-radius:999px;margin:0 3px;background:{"#3B82F6" if i <= paso else "rgba(148,163,184,0.3)"};"></span>'
        for i in range(1, total + 1)
    )
    st.markdown(f'<div style="text-align:center;margin-bottom:14px;">{dots}</div>', unsafe_allow_html=True)


@st.dialog(" ", width="small")
def render_onboarding_dialog(usuarios_df: pd.DataFrame, repo) -> None:
    paso = st.session_state.get("ob_step", 1)
    _render_step_dots(paso, 5)

    if paso == 1:
        st.markdown("#### Iniciá sesión o creá tu cuenta")
        st.caption("Ingresá tu mail para retomar tu perfil o configurar uno nuevo.")

        email_in = st.text_input(
            "Correo electrónico",
            value=st.session_state.get("ob_email", ""),
            placeholder="tu@email.com",
            label_visibility="collapsed",
        )

        if st.button("Continuar con mail  →", type="primary", use_container_width=True):
            email_clean = email_in.strip().lower()
            if not email_clean or "@" not in email_clean:
                st.error("Ingresá un correo válido.")
            else:
                existente = repo.get_usuario_por_email(email_clean)
                if existente:
                    st.session_state["usuario_id"] = int(existente["id"])
                    st.session_state["mostrar_onboarding"] = False
                    st.session_state["ob_step"] = 1
                    st.rerun()
                else:
                    st.session_state["ob_email"] = email_clean
                    st.session_state["ob_step"] = 2
                    st.rerun()

        if st.button("Continuar con Google", use_container_width=True):
            st.session_state["ob_email"] = email_in.strip().lower() if "@" in email_in else ""
            st.session_state["ob_step"] = 2
            st.rerun()
        st.caption("Modo local (OAuth 2.0 real previsto para próximas versiones).")

        if not usuarios_df.empty:
            st.divider()
            st.caption("¿Querés explorar primero con 6 meses de datos de ejemplo?")
            cols = st.columns(min(len(usuarios_df), 2))
            for idx, (_, row) in enumerate(usuarios_df.head(2).iterrows()):
                if cols[idx].button(
                    f"Demo: {row['nombre']}",
                    key=f"dlg_demo_{int(row['id'])}",
                    use_container_width=True,
                ):
                    st.session_state["usuario_id"] = int(row["id"])
                    st.session_state["mostrar_onboarding"] = False
                    st.session_state["ob_step"] = 1
                    st.rerun()

    elif paso == 2:
        st.markdown("#### ¿Cómo querés que te llamemos?")
        nombre_in = st.text_input(
            "Nombre",
            value=st.session_state.get("ob_nombre", ""),
            placeholder="Ej. Nacho",
            label_visibility="collapsed",
        )

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        c_back, c_next = st.columns(2)
        if c_back.button("←  Volver", use_container_width=True):
            st.session_state["ob_nombre"] = nombre_in
            st.session_state["ob_step"] = 1
            st.rerun()
        if c_next.button("Siguiente  →", type="primary", use_container_width=True):
            if not nombre_in.strip():
                st.error("Contanos cómo te llamás para continuar.")
            else:
                st.session_state["ob_nombre"] = nombre_in.strip()
                st.session_state["ob_step"] = 3
                st.rerun()

    elif paso == 3:
        st.markdown("#### ¿Cuánto ganás por mes aproximadamente?")
        sueldo_in = st.text_input(
            "Ingreso mensual (ARS)",
            value=st.session_state.get("ob_sueldo_txt", ""),
            placeholder="Ej. 1.500.000",
        )

        horas_in = st.text_input(
            "¿Cuántas horas trabajás por semana?",
            value=st.session_state.get("ob_horas_txt", ""),
            placeholder="Ej. 40",
        )

        st.markdown(
            "<p style='font-size:0.78rem; color:#94A3B8; margin-top:10px;'>"
            "🔒 Tus datos son anónimos, se guardan únicamente en tu base local y no se comparten ni venden a terceros."
            "</p>",
            unsafe_allow_html=True,
        )

        c_back, c_next = st.columns(2)
        if c_back.button("←  Volver", use_container_width=True):
            st.session_state["ob_sueldo_txt"] = sueldo_in
            st.session_state["ob_horas_txt"] = horas_in
            st.session_state["ob_step"] = 2
            st.rerun()
        if c_next.button("Siguiente  →", type="primary", use_container_width=True):
            sueldo_val = parse_monto_libre(sueldo_in)
            horas_val = parse_monto_libre(horas_in)
            if sueldo_val is None:
                st.error("Ingresá un monto mensual válido (ej. 1.500.000).")
            elif horas_val is None or horas_val > 168:
                st.error("Ingresá tus horas semanales (entre 1 y 168, ej. 40).")
            else:
                st.session_state["ob_sueldo_txt"] = fmt_miles(sueldo_val)
                st.session_state["ob_horas_txt"] = horas_in
                st.session_state["ob_sueldo_val"] = sueldo_val
                st.session_state["ob_horas_val"] = horas_val
                st.session_state["ob_step"] = 4
                st.rerun()

    elif paso == 4:
        render_hormiga_clickable_heading()
        st.caption("Tocá las palabras resaltadas arriba si querés saber qué es.")

        sueldo_val = float(st.session_state.get("ob_sueldo_val", 1500000.0))
        hormiga_pct = st.session_state.get("ob_hormiga_pct", 2.0)

        hormiga_pct = st.slider(
            "Porcentaje del ingreso",
            min_value=0.5,
            max_value=5.0,
            value=float(hormiga_pct),
            step=0.25,
            format="%.2f%%",
            label_visibility="collapsed",
        )
        st.session_state["ob_hormiga_pct"] = hormiga_pct

        render_hormiga_valor_card(sueldo_val * (hormiga_pct / 100.0), hormiga_pct)
        st.caption("Cualquier compra prescindible repetida de este monto o menos se marcará como gasto hormiga.")

        c_back, c_next = st.columns(2)
        if c_back.button("←  Volver", use_container_width=True):
            st.session_state["ob_step"] = 3
            st.rerun()
        if c_next.button("Siguiente  →", type="primary", use_container_width=True):
            st.session_state["ob_step"] = 5
            st.rerun()

    elif paso == 5:
        st.markdown("#### Tus gastos fijos mensuales")
        st.caption(
            "Cargá tus compromisos fijos (alquiler, servicios, suscripciones, colegio). "
            "Los próximos meses la app estima su valor automáticamente según lo que vayas pagando."
        )

        fijos_lista: list[dict] = st.session_state.setdefault("ob_fijos", [])

        opciones = [p["nombre"] for p in PLANTILLAS_FIJOS]
        sel_tipo = st.selectbox("Elegí un gasto fijo", opciones, key="ob_fijo_sel")
        plantilla = next(p for p in PLANTILLAS_FIJOS if p["nombre"] == sel_tipo)

        nombre_custom = sel_tipo
        categoria_final = plantilla["categoria"]
        if sel_tipo == "Otro gasto fijo...":
            nombre_custom = st.text_input("Nombre del gasto fijo", placeholder="Ej. Obra social o cochera", key="ob_fijo_otro")
            categoria_final = nombre_custom.strip()

        c_m, c_d = st.columns([0.68, 0.32])
        monto_fijo_txt = c_m.text_input("Monto aproximado (ARS)", placeholder="Ej. 450.000", key="ob_fijo_monto")
        dia_fijo = c_d.number_input("Día aprox.", min_value=1, max_value=31, value=int(plantilla["dia"]), key="ob_fijo_dia")

        if st.button("+ Agregar a mi lista", use_container_width=True):
            monto_val = parse_monto_libre(monto_fijo_txt)
            if not nombre_custom.strip():
                st.error("Escribí el nombre del gasto fijo.")
            elif monto_val is None:
                st.error("Ingresá un monto válido mayor a 0.")
            else:
                fijos_lista = [f for f in fijos_lista if f["nombre"].lower() != nombre_custom.strip().lower()]
                fijos_lista.append(
                    {
                        "nombre": nombre_custom.strip(),
                        "categoria": categoria_final or nombre_custom.strip(),
                        "prescindible": plantilla["prescindible"],
                        "monto": monto_val,
                        "dia_vencimiento": int(dia_fijo),
                    }
                )
                st.session_state["ob_fijos"] = fijos_lista
                st.rerun()

        if fijos_lista:
            total_f = sum(f["monto"] for f in fijos_lista)
            st.markdown(f"**Cargados ({len(fijos_lista)}) · Total estimado: {fmt_ars(total_f)}/mes**")
            for idx, item in enumerate(fijos_lista):
                fi_l, fi_r = st.columns([0.85, 0.15], vertical_alignment="center")
                fi_l.markdown(f"- **{item['nombre']}** — {fmt_ars(item['monto'])} *(día {item['dia_vencimiento']})*")
                if fi_r.button("✕", key=f"del_ob_fijo_{idx}"):
                    fijos_lista.pop(idx)
                    st.session_state["ob_fijos"] = fijos_lista
                    st.rerun()

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        c_back, c_finish = st.columns(2)
        if c_back.button("←  Volver", use_container_width=True):
            st.session_state["ob_step"] = 4
            st.rerun()
        label_fin = "Guardar y empezar  →" if fijos_lista else "Omitir por ahora  →"
        if c_finish.button(label_fin, type="primary", use_container_width=True):
            nuevo_id = repo.create_usuario_con_onboarding(
                nombre=st.session_state["ob_nombre"],
                email=st.session_state.get("ob_email"),
                sueldo_mensual=float(st.session_state.get("ob_sueldo_val", 0.0)),
                horas_semanales=float(st.session_state.get("ob_horas_val", 40.0)),
                hormiga_pct_tope=float(st.session_state.get("ob_hormiga_pct", 2.0)),
                fijos_iniciales=fijos_lista,
            )
            st.session_state["usuario_id"] = nuevo_id
            st.session_state["mostrar_onboarding"] = False
            st.session_state["ob_step"] = 1
            for k in (
                "ob_email",
                "ob_nombre",
                "ob_sueldo_txt",
                "ob_horas_txt",
                "ob_sueldo_val",
                "ob_horas_val",
                "ob_fijos",
            ):
                st.session_state.pop(k, None)
            st.rerun()


@st.dialog("Registrar gasto", width="small")
def render_nuevo_gasto_dialog(usuario_id: int, cats_activas: pd.DataFrame, mps_activos: pd.DataFrame, repo) -> None:
    g_cat_map = {r["nombre"]: int(r["id"]) for _, r in cats_activas.iterrows()}
    g_mp_map = {r["nombre"]: int(r["id"]) for _, r in mps_activos.iterrows()}

    g_monto_txt = st.text_input("¿Cuánto gastaste? (ARS)", placeholder="Ej. 15.000")
    c1, c2 = st.columns(2)
    g_cat = c1.selectbox("Rubro", list(g_cat_map.keys()))
    g_mp = c2.selectbox("Medio de pago", list(g_mp_map.keys()))
    g_fecha = st.date_input("Fecha", value=date.today())
    g_desc = st.text_input("Detalle (opcional)", placeholder="Ej. Supermercado o café")

    if st.button("Guardar gasto", type="primary", use_container_width=True):
        g_monto = parse_monto_libre(g_monto_txt)
        if g_monto is None:
            st.error("Ingresá un monto válido mayor a 0.")
        else:
            repo.insert_gasto(usuario_id, g_cat_map[g_cat], g_mp_map[g_mp], g_monto, g_fecha, g_desc)
            st.session_state["abrir_nuevo_gasto"] = False
            st.rerun()


@st.dialog("Nuevo gasto fijo", width="small")
def render_nuevo_fijo_dialog(usuario_id: int, cats_activas: pd.DataFrame, mps_activos: pd.DataFrame, repo) -> None:
    f_cats_fijas = cats_activas[cats_activas["tipo"] == "fijo"]
    if f_cats_fijas.empty:
        f_cats_fijas = cats_activas
    fr_cat_map = {r["nombre"]: int(r["id"]) for _, r in f_cats_fijas.iterrows()}
    fr_mp_map = {r["nombre"]: int(r["id"]) for _, r in mps_activos.iterrows()}

    fr_nombre = st.text_input("Nombre del compromiso", placeholder="Ej. Alquiler, Gimnasio o Colegio")
    fr_monto_txt = st.text_input("Monto mensual estimado (ARS)", placeholder="Ej. 450.000")
    c1, c2 = st.columns(2)
    fr_cat = c1.selectbox("Rubro fijo", list(fr_cat_map.keys()))
    fr_mp = c2.selectbox("Medio habitual", list(fr_mp_map.keys()))
    fr_dia = st.number_input("Día aproximado de vencimiento", min_value=1, max_value=31, value=10)

    if st.button("Guardar gasto fijo", type="primary", use_container_width=True):
        fr_monto = parse_monto_libre(fr_monto_txt)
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
            st.session_state["abrir_nuevo_fijo"] = False
            st.rerun()


@st.dialog("Confirmar gasto fijo", width="small")
def render_pagar_fijo_dialog(usuario_id: int, fijo_row: dict, repo) -> None:
    st.markdown(f"#### {fijo_row['nombre']}")
    st.caption(f"Rubro: {fijo_row['categoria']} · Medio habitual: {fijo_row['medio_pago']}")

    monto_txt = st.text_input(
        "Monto final pagado (ARS)",
        value=fmt_miles(float(fijo_row["monto_estimado_mes"])),
        placeholder="Ej. 450.000",
    )
    fecha_pago = st.date_input("Fecha de pago", value=date.today())

    if st.button("Confirmar pago", type="primary", use_container_width=True):
        monto_val = parse_monto_libre(monto_txt)
        if monto_val is None:
            st.error("Ingresá un monto válido mayor a 0.")
        else:
            repo.insert_gasto(
                usuario_id=usuario_id,
                categoria_id=int(fijo_row["categoria_id"]),
                medio_pago_id=int(fijo_row["medio_pago_id"]),
                monto=monto_val,
                fecha=fecha_pago,
                descripcion=str(fijo_row["nombre"]),
            )
            st.session_state.pop("fijo_a_pagar", None)
            st.rerun()
