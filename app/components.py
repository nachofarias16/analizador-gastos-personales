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


def inject_global_styles() -> None:
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

            html, body, [class*="css"] {
                font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif !important;
            }
            .mono {
                font-family: 'JetBrains Mono', ui-monospace, monospace !important;
                font-variant-numeric: tabular-nums !important;
            }
            [data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
            button.step-up, button.step-down { display: none !important; }
            .block-container {
                max-width: 1080px;
                padding-top: 1.4rem;
                padding-bottom: 3rem;
            }
            [data-testid="stVerticalBlockBorderWrapper"] {
                border-color: #242930 !important;
                border-radius: 10px !important;
                background-color: #16191D !important;
            }
            .stButton > button {
                border-radius: 8px !important;
                font-weight: 600 !important;
                letter-spacing: -0.01em !important;
            }
            .tour-bar {
                background: #141C19;
                border: 1px solid #10B981;
                border-left: 4px solid #10B981;
                border-radius: 10px;
                padding: 14px 18px;
                margin-bottom: 16px;
            }
            .spotlight-wrap {
                border: 1.5px solid #10B981;
                border-radius: 12px;
                padding: 4px;
                background: rgba(16, 185, 129, 0.04);
                margin-bottom: 14px;
            }
            .status-dot {
                display: inline-block;
                width: 7px;
                height: 7px;
                border-radius: 50%;
                margin-right: 7px;
                vertical-align: middle;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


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


def render_chart_header(titulo: str, insight: str) -> None:
    st.markdown(
        f"""
        <div style="margin-bottom: 8px;">
            <div style="font-size: 0.98rem; font-weight: 700; color: #F4F4F0; letter-spacing: -0.01em;">{titulo}</div>
            <div style="font-size: 0.83rem; color: #8E95A0; margin-top: 2px;">{insight}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hormiga_clickable_heading() -> None:
    st.markdown(
        """
        <style>
            details.hormiga-inline summary {
                list-style: none;
                cursor: pointer;
                font-size: 1.08rem;
                font-weight: 700;
                color: #F4F4F0;
                line-height: 1.45;
                margin-bottom: 6px;
            }
            details.hormiga-inline summary::-webkit-details-marker { display: none; }
            details.hormiga-inline .term-chip {
                color: #34D399;
                background: rgba(16, 185, 129, 0.12);
                border-bottom: 1.5px dashed #10B981;
                border-radius: 5px;
                padding: 1px 6px;
                transition: background 0.15s ease;
            }
            details.hormiga-inline summary:hover .term-chip {
                background: rgba(16, 185, 129, 0.24);
            }
            details.hormiga-inline .term-explanation {
                background: #14171B;
                border: 1px solid #262C34;
                border-left: 3px solid #10B981;
                border-radius: 8px;
                padding: 12px 14px;
                margin: 8px 0 12px 0;
                font-size: 0.86rem;
                color: #CBD5E1;
                line-height: 1.5;
            }
        </style>
        <details class="hormiga-inline">
            <summary>
                ¿Hasta qué monto considerás un <span class="term-chip">gasto hormiga</span>?
            </summary>
            <div class="term-explanation">
                <strong style="color:#F4F4F0;">¿Qué es y por qué conviene frenarlo?</strong><br>
                Son compras chicas y repetidas que parecen inofensivas (café al paso, kiosco, delivery).
                Cada una cuesta poco, pero sumadas todo el mes y el año pueden llevarse una gran parte de tu sueldo.<br><br>
                Viene en <strong>2% de tu ingreso</strong> para que no quede viejo con la inflación, pero podés ajustarlo abajo.
            </div>
        </details>
        """,
        unsafe_allow_html=True,
    )


def render_hormiga_valor_card(monto_pesos: float, porcentaje: float) -> None:
    st.markdown(
        f"""
        <div style="
            background: #14171B;
            border: 1px solid #262C34;
            border-radius: 10px;
            padding: 16px 20px;
            text-align: center;
            margin: 8px 0 10px 0;
        ">
            <div style="font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.08em; color: #8E95A0;">
                Compras de hasta
            </div>
            <div class="mono" style="font-size: 2.2rem; font-weight: 700; color: #F4F4F0; line-height: 1.15; margin: 4px 0;">
                {fmt_ars(monto_pesos)}
            </div>
            <div class="mono" style="font-size: 0.82rem; color: #34D399;">
                {porcentaje:.2f}% de tu ingreso mensual
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def inject_spotlight_tour(usuario_nombre: str) -> None:
    nombre_js = usuario_nombre.replace("\\", "\\\\").replace("'", "\\'").replace('"', '\\"')
    components.html(
        f"""
        <script>
        (function() {{
            const win = window.parent;
            const doc = win.document;

            const old = doc.getElementById("platapp-tour-root");
            if (old) old.remove();

            const steps = [
                {{
                    target: null,
                    eyebrow: "Bienvenido a Platapp",
                    title: "Hola, {nombre_js}. Te guiamos en 30 segundos",
                    body: "Primero vamos a ver tus gastos fijos del mes, después tu saldo disponible real, tu racha y dónde consultar tus estadísticas.",
                    cta: "Empezar  →"
                }},
                {{
                    target: "fijos",
                    eyebrow: "Paso 1 de 5 · Gastos fijos",
                    title: "Cargá tus compromisos fijos una sola vez",
                    body: "Alquiler, luz, gas, internet o gimnasio: se descuentan solos de tu disponible cada mes. Cuando cambie el precio, tocás Editar y listo.",
                    cta: "Siguiente  →"
                }},
                {{
                    target: "balance",
                    eyebrow: "Paso 2 de 5 · Tu disponible real",
                    title: "Cuánta plata te queda para llegar a fin de mes",
                    body: "Este número ya resta lo que gastaste y reserva tus fijos pendientes. Arriba a la derecha ves si a este ritmo cerrás el mes a favor.",
                    cta: "Siguiente  →"
                }},
                {{
                    target: "racha",
                    eyebrow: "Paso 3 de 5 · Tu racha",
                    title: "Cuidá tu llama sin gastos prescindibles",
                    body: "Cada día consecutivo sin compras evitables agranda la llama y cambia su color por semana, hasta llegar al nivel violeta al cumplir un mes.",
                    cta: "Siguiente  →"
                }},
                {{
                    target: "ultimos",
                    eyebrow: "Paso 4 de 5 · Costo en tiempo",
                    title: "Cada compra traducida a tu trabajo",
                    body: "Debajo de cada monto ves cuántas horas de tu jornada te costó ese gasto. Para sumar uno nuevo, usá el botón verde + Nuevo gasto arriba.",
                    cta: "Siguiente  →"
                }},
                {{
                    target: "nav",
                    eyebrow: "Paso 5 de 5 · Navegación",
                    title: "Todo a un clic desde arriba",
                    body: "Desde esta barra pasás en un toque a Estadísticas (con inflación oficial del INDEC y gasto hormiga) o a Movimientos para ver tu historial y editar fijos.",
                    cta: "¡Listo, empezar!"
                }}
            ];

            const styleId = "platapp-tour-styles";
            if (!doc.getElementById(styleId)) {{
                const st = doc.createElement("style");
                st.id = styleId;
                st.textContent = `
                    #platapp-tour-root {{
                        position: fixed;
                        inset: 0;
                        z-index: 999999;
                        pointer-events: auto;
                        opacity: 0;
                        transition: opacity 0.28s ease;
                        font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
                    }}
                    #platapp-tour-root.visible {{ opacity: 1; }}
                    .pt-shade {{
                        position: fixed;
                        background: rgba(7, 9, 11, 0.72);
                        backdrop-filter: blur(4px);
                        -webkit-backdrop-filter: blur(4px);
                        transition: all 0.36s cubic-bezier(0.22, 1, 0.36, 1);
                    }}
                    .pt-ring {{
                        position: fixed;
                        border: 2px solid #10B981;
                        border-radius: 12px;
                        box-shadow: 0 0 0 4px rgba(16, 185, 129, 0.16), 0 12px 32px rgba(0, 0, 0, 0.45);
                        pointer-events: none;
                        transition: all 0.36s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.25s ease;
                    }}
                    .pt-card {{
                        position: fixed;
                        width: 360px;
                        max-width: calc(100vw - 32px);
                        background: #16191D;
                        border: 1px solid #2C333C;
                        border-radius: 14px;
                        padding: 20px 22px;
                        box-shadow: 0 24px 56px rgba(0, 0, 0, 0.65);
                        color: #F4F4F0;
                        transition: top 0.36s cubic-bezier(0.22, 1, 0.36, 1),
                                    left 0.36s cubic-bezier(0.22, 1, 0.36, 1),
                                    transform 0.36s cubic-bezier(0.22, 1, 0.36, 1),
                                    opacity 0.24s ease;
                    }}
                    .pt-eyebrow {{
                        font-size: 0.72rem;
                        font-weight: 700;
                        text-transform: uppercase;
                        letter-spacing: 0.08em;
                        color: #34D399;
                        margin-bottom: 6px;
                    }}
                    .pt-title {{
                        font-size: 1.08rem;
                        font-weight: 700;
                        color: #F4F4F0;
                        margin-bottom: 8px;
                        line-height: 1.3;
                    }}
                    .pt-body {{
                        font-size: 0.88rem;
                        color: #B6BDC7;
                        line-height: 1.5;
                        margin-bottom: 16px;
                    }}
                    .pt-dots {{
                        display: flex;
                        gap: 5px;
                        margin-bottom: 14px;
                    }}
                    .pt-dot {{
                        height: 5px;
                        width: 7px;
                        border-radius: 999px;
                        background: #2C333C;
                        transition: all 0.25s ease;
                    }}
                    .pt-dot.active {{
                        width: 22px;
                        background: #10B981;
                    }}
                    .pt-dot.done {{
                        background: rgba(16, 185, 129, 0.5);
                    }}
                    .pt-actions {{
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        gap: 8px;
                    }}
                    .pt-btn-group {{
                        display: flex;
                        gap: 8px;
                    }}
                    .pt-btn {{
                        border: none;
                        border-radius: 8px;
                        padding: 8px 14px;
                        font-size: 0.84rem;
                        font-weight: 600;
                        cursor: pointer;
                        font-family: inherit;
                        transition: background 0.15s ease, color 0.15s ease;
                    }}
                    .pt-btn-ghost {{
                        background: transparent;
                        color: #8E95A0;
                        padding-left: 4px;
                    }}
                    .pt-btn-ghost:hover {{ color: #F4F4F0; }}
                    .pt-btn-sec {{
                        background: #22272E;
                        color: #E5E7EB;
                    }}
                    .pt-btn-sec:hover {{ background: #2D343E; }}
                    .pt-btn-pri {{
                        background: #10B981;
                        color: #08120E;
                    }}
                    .pt-btn-pri:hover {{ background: #34D399; }}
                `;
                doc.head.appendChild(st);
            }}

            const root = doc.createElement("div");
            root.id = "platapp-tour-root";
            root.innerHTML = `
                <div class="pt-shade" id="pt-top"></div>
                <div class="pt-shade" id="pt-bottom"></div>
                <div class="pt-shade" id="pt-left"></div>
                <div class="pt-shade" id="pt-right"></div>
                <div class="pt-ring" id="pt-ring"></div>
                <div class="pt-card" id="pt-card">
                    <div class="pt-dots" id="pt-dots"></div>
                    <div class="pt-eyebrow" id="pt-eyebrow"></div>
                    <div class="pt-title" id="pt-title"></div>
                    <div class="pt-body" id="pt-body"></div>
                    <div class="pt-actions">
                        <button class="pt-btn pt-btn-ghost" id="pt-skip">Omitir</button>
                        <div class="pt-btn-group">
                            <button class="pt-btn pt-btn-sec" id="pt-prev">←</button>
                            <button class="pt-btn pt-btn-pri" id="pt-next"></button>
                        </div>
                    </div>
                </div>
            `;
            doc.body.appendChild(root);

            const elTop = root.querySelector("#pt-top");
            const elBottom = root.querySelector("#pt-bottom");
            const elLeft = root.querySelector("#pt-left");
            const elRight = root.querySelector("#pt-right");
            const elRing = root.querySelector("#pt-ring");
            const elCard = root.querySelector("#pt-card");
            const elDots = root.querySelector("#pt-dots");
            const elEyebrow = root.querySelector("#pt-eyebrow");
            const elTitle = root.querySelector("#pt-title");
            const elBody = root.querySelector("#pt-body");
            const btnPrev = root.querySelector("#pt-prev");
            const btnNext = root.querySelector("#pt-next");
            const btnSkip = root.querySelector("#pt-skip");

            let idx = 0;

            function findTarget(name) {{
                if (!name) return null;
                const direct = doc.querySelector(`[data-tour-target="${{name}}"]`);
                if (direct) return direct;
                const anchor = doc.querySelector(`[data-tour-anchor="${{name}}"]`);
                if (!anchor) return null;
                if (name === "nav") return anchor.closest('[data-testid="stHorizontalBlock"]') || anchor.parentElement;
                return anchor.closest('[data-testid="stVerticalBlockBorderWrapper"]') || anchor.parentElement;
            }}

            function positionAll() {{
                const step = steps[idx];
                const vw = win.innerWidth;
                const vh = win.innerHeight;
                const target = findTarget(step.target);

                if (!target) {{
                    // Paso de bienvenida: difuminado completo con tarjeta centrada.
                    elTop.style.cssText = "top:0;left:0;width:100vw;height:100vh;";
                    elBottom.style.cssText = "top:100vh;left:0;width:100vw;height:0;";
                    elLeft.style.cssText = "top:0;left:0;width:0;height:0;";
                    elRight.style.cssText = "top:0;left:100vw;width:0;height:0;";
                    elRing.style.opacity = "0";
                    elCard.style.top = "50%";
                    elCard.style.left = "50%";
                    elCard.style.transform = "translate(-50%, -50%)";
                    return;
                }}

                const rect = target.getBoundingClientRect();
                const pad = 8;
                const top = Math.max(0, rect.top - pad);
                const left = Math.max(0, rect.left - pad);
                const width = Math.min(vw - left, rect.width + pad * 2);
                const height = Math.min(vh - top, rect.height + pad * 2);
                const bottom = top + height;
                const right = left + width;

                elTop.style.cssText = `top:0;left:0;width:100vw;height:${{top}}px;`;
                elBottom.style.cssText = `top:${{bottom}}px;left:0;width:100vw;height:${{Math.max(0, vh - bottom)}}px;`;
                elLeft.style.cssText = `top:${{top}}px;left:0;width:${{left}}px;height:${{height}}px;`;
                elRight.style.cssText = `top:${{top}}px;left:${{right}}px;width:${{Math.max(0, vw - right)}}px;height:${{height}}px;`;

                elRing.style.opacity = "1";
                elRing.style.top = `${{top}}px`;
                elRing.style.left = `${{left}}px`;
                elRing.style.width = `${{width}}px`;
                elRing.style.height = `${{height}}px`;

                const cardW = Math.min(360, vw - 32);
                const cardH = elCard.offsetHeight || 220;
                let cardTop = bottom + 14;
                if (cardTop + cardH > vh - 16) {{
                    cardTop = Math.max(16, top - cardH - 14);
                }}
                let cardLeft = Math.min(Math.max(16, left), vw - cardW - 16);

                elCard.style.transform = "translate(0, 0)";
                elCard.style.top = `${{cardTop}}px`;
                elCard.style.left = `${{cardLeft}}px`;
            }}

            function renderStep() {{
                const step = steps[idx];
                elEyebrow.textContent = step.eyebrow;
                elTitle.textContent = step.title;
                elBody.textContent = step.body;
                btnNext.textContent = step.cta;
                btnPrev.style.display = idx === 0 ? "none" : "inline-block";
                elDots.innerHTML = steps.map((_, i) =>
                    `<span class="pt-dot ${{i === idx ? 'active' : (i < idx ? 'done' : '')}}"></span>`
                ).join("");

                const target = findTarget(step.target);
                if (target) {{
                    target.scrollIntoView({{ behavior: "smooth", block: "center" }});
                    setTimeout(positionAll, 240);
                }}
                positionAll();
            }}

            function closeTour() {{
                root.classList.remove("visible");
                win.removeEventListener("resize", positionAll);
                win.removeEventListener("scroll", positionAll, true);
                setTimeout(() => root.remove(), 280);
            }}

            btnNext.addEventListener("click", () => {{
                if (idx < steps.length - 1) {{
                    idx += 1;
                    renderStep();
                }} else {{
                    closeTour();
                }}
            }});
            btnPrev.addEventListener("click", () => {{
                if (idx > 0) {{
                    idx -= 1;
                    renderStep();
                }}
            }});
            btnSkip.addEventListener("click", closeTour);

            win.addEventListener("resize", positionAll);
            win.addEventListener("scroll", positionAll, true);

            renderStep();
            requestAnimationFrame(() => root.classList.add("visible"));
        }})();
        </script>
        """,
        height=0,
    )


def render_balance_hero(
    saldo_disponible: float | None,
    ingreso_mes: float,
    gastado_mes: float,
    fijos_pendientes: float = 0.0,
    saldo_proyectado: float | None = None,
    ingreso_estimado: bool = False,
    highlight: bool = False,
) -> None:
    if saldo_disponible is None or ingreso_mes <= 0:
        titulo_monto = "Cargá tu ingreso del mes"
        color_monto = "#F4F4F0"
    elif saldo_disponible >= 0:
        titulo_monto = fmt_ars(saldo_disponible)
        color_monto = "#F4F4F0"
    else:
        titulo_monto = f"- {fmt_ars(abs(saldo_disponible))}"
        color_monto = "#F87171"

    borde = "1.5px solid #10B981" if highlight else "1px solid #242930"
    nota_proy = ""
    if saldo_proyectado is not None and ingreso_mes > 0 and gastado_mes > 0:
        if saldo_proyectado >= 0:
            nota_proy = f"Proyección al cierre: <span class='mono' style='color:#34D399;'>+{fmt_ars(saldo_proyectado)}</span>"
        else:
            nota_proy = f"Proyección al cierre: <span class='mono' style='color:#F87171;'>-{fmt_ars(abs(saldo_proyectado))}</span>"
        if ingreso_estimado:
            nota_proy += " · ingreso estimado del mes anterior"

    st.markdown(
        f"""
        <div data-tour-target="balance" style="
            background: #16191D;
            border: {borde};
            border-radius: 10px;
            padding: 24px 26px 20px 26px;
            margin-bottom: 16px;
        ">
            <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;">
                <span style="font-size:0.78rem;text-transform:uppercase;letter-spacing:0.08em;color:#8E95A0;font-weight:600;">
                    Disponible para llegar a fin de mes
                </span>
                <span style="font-size:0.82rem;color:#8E95A0;">{nota_proy}</span>
            </div>
            <div class="mono" style="font-size:2.75rem;font-weight:700;color:{color_monto};line-height:1.12;margin:8px 0 16px 0;letter-spacing:-0.03em;">
                {titulo_monto}
            </div>
            <div style="
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 12px;
                padding-top: 14px;
                border-top: 1px solid #242930;
            ">
                <div>
                    <div style="font-size:0.74rem;color:#8E95A0;">Ingreso del mes</div>
                    <div class="mono" style="font-size:0.98rem;font-weight:600;color:#F4F4F0;margin-top:2px;">{fmt_ars(ingreso_mes) if ingreso_mes > 0 else '-'}</div>
                </div>
                <div>
                    <div style="font-size:0.74rem;color:#8E95A0;">Gastado hasta hoy</div>
                    <div class="mono" style="font-size:0.98rem;font-weight:600;color:#F4F4F0;margin-top:2px;">{fmt_ars(gastado_mes)}</div>
                </div>
                <div>
                    <div style="font-size:0.74rem;color:#8E95A0;">Fijos pendientes</div>
                    <div class="mono" style="font-size:0.98rem;font-weight:600;color:{'#F59E0B' if fijos_pendientes > 0 else '#8E95A0'};margin-top:2px;">{fmt_ars(fijos_pendientes)}</div>
                </div>
            </div>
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
            f'padding:11px 14px;border-bottom:1px solid #22262C;">'
            f'<div>'
            f'<div style="font-size:0.92rem;font-weight:600;color:#F4F4F0;">{rubro}</div>'
            f'<div style="font-size:0.78rem;color:#8E95A0;">{detalle} · {fecha_str}</div>'
            f'</div>'
            f'<div style="text-align:right;">'
            f'<div class="mono" style="font-size:0.92rem;font-weight:600;color:#F4F4F0;">{monto_str}</div>'
            f'<div class="mono" style="font-size:0.74rem;color:#34D399;">≈ {horas_str} de trabajo</div>'
            f'</div>'
            f'</div>'
        )
    st.markdown(
        '<div data-tour-target="ultimos" style="background:#16191D;border:1px solid #242930;'
        'border-radius:10px;overflow:hidden;">'
        + "".join(items_html)
        + "</div>",
        unsafe_allow_html=True,
    )


def render_movimientos_feed(df: pd.DataFrame) -> None:
    items_html = []
    for _, row in df.iterrows():
        es_ingreso = row["tipo_mov"] == "ingreso"
        rubro = str(row["rubro"])
        detalle = str(row["detalle"]).strip() or str(row["medio"])
        fecha_str = pd.to_datetime(row["fecha"]).strftime("%d/%m/%Y")
        color_monto = "#34D399" if es_ingreso else "#F4F4F0"
        prefijo = "+ " if es_ingreso else "- "
        monto_str = f"{prefijo}{fmt_ars(row['monto'])}"
        sub_der = str(row["medio"])
        items_html.append(
            f'<div style="display:flex;justify-content:space-between;align-items:center;'
            f'padding:11px 16px;border-bottom:1px solid #22262C;">'
            f'<div>'
            f'<div style="font-size:0.92rem;font-weight:600;color:#F4F4F0;">{rubro}</div>'
            f'<div style="font-size:0.78rem;color:#8E95A0;">{detalle} · {fecha_str}</div>'
            f'</div>'
            f'<div style="text-align:right;">'
            f'<div class="mono" style="font-size:0.94rem;font-weight:600;color:{color_monto};">{monto_str}</div>'
            f'<div style="font-size:0.76rem;color:#8E95A0;">{sub_der}</div>'
            f'</div>'
            f'</div>'
        )
    st.markdown(
        '<div data-tour-target="ultimos" style="background:#16191D;border:1px solid #242930;'
        'border-radius:10px;overflow:hidden;">'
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
            "glow": "rgba(100,116,139,0.16)",
            "size": 40,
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
            "glow": "rgba(245,158,11,0.22)",
            "size": 48,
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
            "glow": "rgba(249,115,22,0.26)",
            "size": 56,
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
            "glow": "rgba(239,68,68,0.28)",
            "size": 64,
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
            "glow": "rgba(6,182,212,0.32)",
            "size": 70,
            "next_target": 30,
            "next_label": f"Faltan {30 - dias} días para la llama violeta (1 mes)",
            "base": 14,
        }
    return {
        "nivel": "Llama violeta (1 mes+)",
        "mensaje": "Nivel máximo alcanzado: un mes o más sin gastos prescindibles.",
        "outer": "#9333EA",
        "inner": "#F5D0FE",
        "glow": "rgba(147,51,234,0.38)",
        "size": 78,
        "next_target": dias,
        "next_label": "Nivel máximo desbloqueado",
        "base": 30,
    }


def _flame_svg(size: int, outer: str, inner: str, glow: str) -> str:
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 64 64" fill="none" '
        f'style="filter: drop-shadow(0 0 10px {glow}); flex-shrink: 0;">'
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
    highlight: bool = False,
) -> None:
    tier = _streak_tier(racha_actual)
    svg = _flame_svg(tier["size"], tier["outer"], tier["inner"], tier["glow"])
    span = max(tier["next_target"] - tier["base"], 1)
    progreso = 100 if racha_actual >= 30 else int(min(max((racha_actual - tier["base"]) / span, 0), 1) * 100)

    record_str = f"{mejor_racha} días"
    if inicio_mejor and fin_mejor:
        record_str += f" ({inicio_mejor} al {fin_mejor})"

    borde = "1.5px solid #10B981" if highlight else "1px solid #242930"
    html = f"""
    <div data-tour-target="racha" style="
        background: #16191D;
        border: {borde};
        border-left: 3px solid {tier['outer']};
        border-radius: 10px;
        padding: 16px 20px;
        display: flex;
        align-items: center;
        gap: 18px;
        margin-bottom: 16px;
    ">
        <div style="display:flex; align-items:center; justify-content:center; min-width:78px;">
            {svg}
        </div>
        <div style="flex: 1;">
            <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                <span class="mono" style="font-size: 1.3rem; font-weight: 700; color: #F4F4F0;">
                    {racha_actual} {'día' if racha_actual == 1 else 'días'}
                </span>
                <span style="font-size: 1rem; font-weight: 600; color: #D1D5DB;">
                    sin gastos prescindibles
                </span>
                <span style="
                    background: {tier['glow']};
                    color: {tier['inner']};
                    border: 1px solid {tier['outer']};
                    border-radius: 6px;
                    padding: 1px 8px;
                    font-size: 0.74rem;
                    font-weight: 600;
                ">{tier['nivel']}</span>
            </div>
            <p style="margin: 4px 0 9px 0; color: #9CA3AF; font-size: 0.87rem;">
                {tier['mensaje']}
            </p>
            <div style="background: #242930; border-radius: 999px; height: 6px; overflow: hidden; margin-bottom: 7px;">
                <div style="width: {progreso}%; height: 100%; background: {tier['outer']}; border-radius: 999px;"></div>
            </div>
            <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px; font-size: 0.78rem; color: #8E95A0;">
                <span>{tier['next_label']}</span>
                <span>Mejor racha: <strong class="mono" style="color:#E5E7EB;">{record_str}</strong></span>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def _render_step_dots(paso: int, total: int = 4) -> None:
    dots = "".join(
        f'<span style="display:inline-block;width:{22 if i == paso else 8}px;height:6px;'
        f'border-radius:999px;margin:0 3px;background:{"#10B981" if i <= paso else "#2A3038"};"></span>'
        for i in range(1, total + 1)
    )
    st.markdown(f'<div style="text-align:center;margin-bottom:14px;">{dots}</div>', unsafe_allow_html=True)


@st.dialog(" ", width="small")
def render_onboarding_dialog(usuarios_demo_df: pd.DataFrame, repo, google_disponible: bool = False) -> None:
    paso = st.session_state.get("ob_step", 1)
    _render_step_dots(paso, 4)

    if paso == 1:
        st.markdown(
            '<div style="text-align:center;font-size:1.5rem;font-weight:800;letter-spacing:-0.03em;margin-bottom:6px;">'
            'Plat<span style="color:#10B981;">app</span></div>',
            unsafe_allow_html=True,
        )
        st.caption("Cada cuenta es privada y se guarda en la nube con tu contraseña.")

        if google_disponible:
            if st.button("Continuar con Google", use_container_width=True):
                from app import auth as auth_mod

                auth_mod.login_with_google()
            st.markdown(
                "<div style='text-align:center;font-size:0.76rem;color:#8E95A0;margin:6px 0;'>o con tu correo</div>",
                unsafe_allow_html=True,
            )

        t_in, t_reg = st.tabs(["Iniciar sesión", "Crear cuenta"])

        with t_in:
            in_email = st.text_input("Correo electrónico", placeholder="tu@email.com", key="login_email")
            in_pass = st.text_input("Contraseña", type="password", placeholder="Tu contraseña", key="login_pass")
            if st.button("Entrar  →", type="primary", use_container_width=True, key="btn_login"):
                if not in_email.strip() or not in_pass:
                    st.error("Completá tu correo y contraseña.")
                else:
                    user = repo.authenticate_usuario(in_email, in_pass)
                    if user is None:
                        st.error("Correo o contraseña incorrectos.")
                    else:
                        st.session_state["usuario_id"] = int(user["id"])
                        st.session_state["es_sesion_demo"] = False
                        st.session_state["mostrar_onboarding"] = False
                        st.session_state["ob_step"] = 1
                        st.rerun()

        with t_reg:
            reg_email = st.text_input(
                "Correo electrónico",
                value=st.session_state.get("ob_email", ""),
                placeholder="tu@email.com",
                key="reg_email",
            )
            reg_pass = st.text_input(
                "Contraseña (mínimo 6 caracteres)",
                type="password",
                placeholder="Elegí una clave privada",
                key="reg_pass",
            )
            reg_pass2 = st.text_input(
                "Repetir contraseña",
                type="password",
                placeholder="Repetí tu clave",
                key="reg_pass2",
            )
            if st.button("Continuar  →", type="primary", use_container_width=True, key="btn_reg"):
                email_clean = reg_email.strip().lower()
                if not email_clean or "@" not in email_clean:
                    st.error("Ingresá un correo válido.")
                elif len(reg_pass) < 6:
                    st.error("La contraseña debe tener al menos 6 caracteres.")
                elif reg_pass != reg_pass2:
                    st.error("Las contraseñas no coinciden.")
                elif repo.get_usuario_por_email(email_clean) is not None:
                    st.error("Ese correo ya está registrado. Entrá desde 'Iniciar sesión'.")
                else:
                    st.session_state["ob_email"] = email_clean
                    st.session_state["ob_password"] = reg_pass
                    st.session_state["ob_provider"] = "local"
                    st.session_state["ob_step"] = 2
                    st.rerun()

        if not usuarios_demo_df.empty:
            st.divider()
            st.caption("¿Solo querés mirar cómo funciona? Probá sin cuenta (datos ficticios):")
            cols = st.columns(min(len(usuarios_demo_df), 2))
            for idx, (_, row) in enumerate(usuarios_demo_df.head(2).iterrows()):
                if cols[idx].button(
                    f"Demo: {row['nombre']}",
                    key=f"dlg_demo_{int(row['id'])}",
                    use_container_width=True,
                ):
                    st.session_state["usuario_id"] = int(row["id"])
                    st.session_state["es_sesion_demo"] = True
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
            if st.session_state.get("ob_provider") == "google":
                from app import auth as auth_mod

                st.session_state["ob_provider"] = "local"
                if auth_mod.google_oidc_enabled():
                    st.logout()
                    return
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
            "<p style='font-size:0.78rem; color:#8E95A0; margin-top:10px;'>"
            "Tu cuenta es privada: nadie más puede ver tus ingresos ni gastos, y los datos no se comparten ni venden a terceros."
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

        c_back, c_finish = st.columns(2)
        if c_back.button("←  Volver", use_container_width=True):
            st.session_state["ob_step"] = 3
            st.rerun()
        if c_finish.button("Entrar a Platapp  →", type="primary", use_container_width=True):
            nuevo_id = repo.create_usuario_con_onboarding(
                nombre=st.session_state["ob_nombre"],
                email=st.session_state.get("ob_email"),
                sueldo_mensual=sueldo_val,
                horas_semanales=float(st.session_state.get("ob_horas_val", 40.0)),
                hormiga_pct_tope=hormiga_pct,
                password=st.session_state.get("ob_password"),
                auth_provider=st.session_state.get("ob_provider", "local"),
            )
            st.session_state["usuario_id"] = nuevo_id
            st.session_state["es_sesion_demo"] = False
            st.session_state["mostrar_onboarding"] = False
            st.session_state["lanzar_tour"] = True
            st.session_state["modo_vista"] = "Inicio"
            st.session_state["ob_step"] = 1
            for k in (
                "ob_email",
                "ob_password",
                "ob_provider",
                "ob_nombre",
                "ob_sueldo_txt",
                "ob_horas_txt",
                "ob_sueldo_val",
                "ob_horas_val",
            ):
                st.session_state.pop(k, None)
            st.rerun()


@st.dialog("Cambiar contraseña", width="small")
def render_cambiar_clave_dialog(usuario_id: int, repo) -> None:
    p_actual = st.text_input("Contraseña actual", type="password")
    p_nueva = st.text_input("Nueva contraseña (mínimo 6 caracteres)", type="password")
    p_rep = st.text_input("Repetir nueva contraseña", type="password")
    if st.button("Actualizar contraseña", type="primary", use_container_width=True):
        if len(p_nueva) < 6:
            st.error("La nueva contraseña debe tener al menos 6 caracteres.")
        elif p_nueva != p_rep:
            st.error("Las contraseñas nuevas no coinciden.")
        else:
            ok, msg = repo.update_password_usuario(usuario_id, p_actual, p_nueva)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)


@st.dialog("Nuevo gasto", width="small")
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
            st.rerun()


@st.dialog("Nuevo ingreso", width="small")
def render_nuevo_ingreso_dialog(usuario_id: int, horas_sem_guardadas: float, repo) -> None:
    i_monto_txt = st.text_input("Monto neto recibido (ARS)", placeholder="Ej. 1.500.000")
    c1, c2 = st.columns(2)
    i_fecha = c1.date_input("Fecha de cobro", value=date.today())
    i_horas_txt = c2.text_input(
        "Horas trabajadas",
        value=str(int(round(horas_sem_guardadas * 4.33))),
        placeholder="Ej. 160",
    )
    i_desc = st.text_input("Detalle (opcional)", placeholder="Ej. Sueldo mensual o freelance")

    if st.button("Guardar ingreso", type="primary", use_container_width=True):
        i_monto = parse_monto_libre(i_monto_txt)
        i_horas = parse_monto_libre(i_horas_txt)
        if i_monto is None:
            st.error("Ingresá un monto válido mayor a 0.")
        elif i_horas is None or i_horas > 744:
            st.error("Ingresá una cantidad de horas válida (1 a 744).")
        else:
            repo.insert_ingreso(usuario_id, i_monto, i_fecha, i_horas, i_desc)
            st.rerun()


@st.dialog("Importar gastos desde CSV", width="small")
def render_importar_csv_dialog(usuario_id: int, usuario_nombre: str, repo) -> None:
    st.caption("Columnas requeridas: `fecha, categoria, medio_pago, monto` y `descripcion` opcional.")
    archivo = st.file_uploader("Elegir archivo CSV", type=["csv"])
    if archivo is not None:
        df_preview = pd.read_csv(archivo)
        st.dataframe(df_preview.head(8), use_container_width=True, hide_index=True)
        if st.button("Importar gastos", type="primary", use_container_width=True):
            insertados, errores = repo.importar_gastos_csv(usuario_id, df_preview)
            if insertados > 0:
                st.success(f"Se importaron {insertados} gastos para {usuario_nombre}.")
            if errores:
                st.warning(f"{len(errores)} filas rechazadas:\n" + "\n".join(f"- {e}" for e in errores))
            if insertados > 0 and not errores:
                st.rerun()


@st.dialog("Agregar gasto fijo", width="small")
def render_nuevo_fijo_dialog(usuario_id: int, cats_activas: pd.DataFrame, mps_activos: pd.DataFrame, repo) -> None:
    opciones = [p["nombre"] for p in PLANTILLAS_FIJOS]
    sel_tipo = st.selectbox("Elegí un compromiso habitual", opciones)
    plantilla = next(p for p in PLANTILLAS_FIJOS if p["nombre"] == sel_tipo)

    fr_nombre = sel_tipo
    if sel_tipo == "Otro gasto fijo...":
        fr_nombre = st.text_input("Nombre del compromiso", placeholder="Ej. Obra social o cochera")

    fr_monto_txt = st.text_input("Monto mensual estimado (ARS)", placeholder="Ej. 450.000")

    f_cats_fijas = cats_activas[cats_activas["tipo"] == "fijo"]
    if f_cats_fijas.empty:
        f_cats_fijas = cats_activas
    fr_cat_map = {r["nombre"]: int(r["id"]) for _, r in f_cats_fijas.iterrows()}
    fr_mp_map = {r["nombre"]: int(r["id"]) for _, r in mps_activos.iterrows()}

    cats_keys = list(fr_cat_map.keys())
    default_cat_idx = cats_keys.index(plantilla["categoria"]) if plantilla["categoria"] in cats_keys else 0
    c1, c2 = st.columns(2)
    fr_cat = c1.selectbox("Rubro fijo", cats_keys, index=default_cat_idx)
    fr_mp = c2.selectbox("Medio habitual", list(fr_mp_map.keys()))
    fr_dia = st.number_input("Día aproximado del mes en que vence", min_value=1, max_value=31, value=int(plantilla["dia"]))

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
            st.rerun()


@st.dialog("Editar gasto fijo", width="small")
def render_editar_fijo_dialog(fijo: dict, cats_activas: pd.DataFrame, mps_activos: pd.DataFrame, repo) -> None:
    f_cats_fijas = cats_activas[cats_activas["tipo"] == "fijo"]
    if f_cats_fijas.empty:
        f_cats_fijas = cats_activas
    fr_cat_map = {r["nombre"]: int(r["id"]) for _, r in f_cats_fijas.iterrows()}
    fr_mp_map = {r["nombre"]: int(r["id"]) for _, r in mps_activos.iterrows()}

    cats_keys = list(fr_cat_map.keys())
    mps_keys = list(fr_mp_map.keys())
    cat_idx = cats_keys.index(fijo["categoria"]) if fijo["categoria"] in cats_keys else 0
    mp_idx = mps_keys.index(fijo["medio_pago"]) if fijo["medio_pago"] in mps_keys else 0

    ed_nombre = st.text_input("Nombre", value=str(fijo["nombre"]))
    ed_monto_txt = st.text_input(
        "Monto mensual estimado (ARS)",
        value=fmt_miles(float(fijo["monto_estimado"])),
        placeholder="Ej. 450.000",
    )
    c1, c2 = st.columns(2)
    ed_cat = c1.selectbox("Rubro fijo", cats_keys, index=cat_idx)
    ed_mp = c2.selectbox("Medio habitual", mps_keys, index=mp_idx)
    ed_dia = st.number_input(
        "Día aproximado de vencimiento",
        min_value=1,
        max_value=31,
        value=int(fijo["dia_vencimiento"]),
    )

    b_save, b_pause = st.columns([0.65, 0.35])
    if b_save.button("Guardar cambios", type="primary", use_container_width=True):
        ed_monto = parse_monto_libre(ed_monto_txt)
        if not ed_nombre.strip():
            st.error("El nombre no puede quedar vacío.")
        elif ed_monto is None:
            st.error("Ingresá un monto válido mayor a 0.")
        else:
            repo.update_fijo_recurrente(
                recurrente_id=int(fijo["id"]),
                nombre=ed_nombre,
                categoria_id=fr_cat_map[ed_cat],
                medio_pago_id=fr_mp_map[ed_mp],
                monto_estimado=ed_monto,
                dia_vencimiento=int(ed_dia),
            )
            st.rerun()

    activo_actual = bool(fijo.get("activo", True))
    if b_pause.button("Pausar" if activo_actual else "Reactivar", use_container_width=True):
        repo.toggle_fijo_recurrente(int(fijo["id"]), not activo_actual)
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
            st.rerun()
