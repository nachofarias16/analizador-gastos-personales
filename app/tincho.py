import json
import time
import streamlit.components.v1 as components


TINCHO_SVG = """
<svg class="tn-svg" viewBox="0 0 300 250" data-mood="ask" data-mouth="closed" role="img" aria-label="Tincho, el carpincho de Platapp">
  <ellipse cx="150" cy="200" rx="100" ry="52" fill="#a56b3a"/>
  <ellipse cx="150" cy="215" rx="70" ry="30" fill="#c8915c"/>
  <g transform="translate(212 178)">
    <path d="M0 0h30l-4 32a4 4 0 0 1-4 3h-14a4 4 0 0 1-4-3z" fill="#7a4a24" stroke="#3b2416" stroke-width="3"/>
    <ellipse cx="15" cy="0" rx="15" ry="5" fill="#10B981" stroke="#3b2416" stroke-width="3"/>
    <path d="M20 0l12-20" stroke="#D1D5DB" stroke-width="3" stroke-linecap="round"/>
  </g>
  <circle cx="88" cy="82" r="16" fill="#8e5a2f"/><circle cx="88" cy="82" r="8" fill="#c98f5e"/>
  <circle cx="212" cy="82" r="16" fill="#8e5a2f"/><circle cx="212" cy="82" r="8" fill="#c98f5e"/>
  <rect x="72" y="66" width="156" height="124" rx="60" fill="#b97b44"/>
  <ellipse cx="150" cy="152" rx="56" ry="34" fill="#d9a66a"/>
  <ellipse cx="150" cy="124" rx="22" ry="11" fill="#3b2416"/>
  <circle cx="142" cy="123" r="3" fill="#8e5a2f"/><circle cx="158" cy="123" r="3" fill="#8e5a2f"/>
  <g class="x blush"><circle cx="98" cy="140" r="11" fill="#ee8f7a" opacity=".55"/><circle cx="202" cy="140" r="11" fill="#ee8f7a" opacity=".55"/></g>
  <path class="x sweat" d="M228 96c-7 10-7 16 0 18s7-8 0-18z" fill="#8ec9ee" stroke="#3b2416" stroke-width="2"/>
  <g class="e e-open">
    <circle cx="112" cy="104" r="8" fill="#1d1209"/><circle cx="188" cy="104" r="8" fill="#1d1209"/>
    <circle cx="115" cy="101" r="2.5" fill="#fff"/><circle cx="191" cy="101" r="2.5" fill="#fff"/>
  </g>
  <g class="e e-blink"><path d="M103 106q9 6 18 0M179 106q9 6 18 0" fill="none" stroke="#1d1209" stroke-width="4" stroke-linecap="round"/></g>
  <g class="e e-angry"><ellipse cx="112" cy="106" rx="8" ry="6" fill="#1d1209"/><ellipse cx="188" cy="106" rx="8" ry="6" fill="#1d1209"/></g>
  <g class="e e-sad">
    <circle cx="112" cy="108" r="8" fill="#1d1209"/><circle cx="188" cy="108" r="8" fill="#1d1209"/>
    <circle cx="115" cy="105" r="3" fill="#fff"/><circle cx="191" cy="105" r="3" fill="#fff"/>
  </g>
  <g class="b b-happy"><path d="M100 88q12-10 24 0M176 88q12-10 24 0" fill="none" stroke="#3b2416" stroke-width="5" stroke-linecap="round"/></g>
  <g class="b b-ask"><path d="M101 90h22M177 84l22-4" fill="none" stroke="#3b2416" stroke-width="5" stroke-linecap="round"/></g>
  <g class="b b-worried"><path d="M101 94l22-8M199 94l-22-8" fill="none" stroke="#3b2416" stroke-width="5" stroke-linecap="round"/></g>
  <g class="b b-angry"><path d="M100 86l24 10M200 86l-24 10" fill="none" stroke="#3b2416" stroke-width="6" stroke-linecap="round"/></g>
  <path class="m m-closed" d="M138 150q12 6 24 0" fill="none" stroke="#3b2416" stroke-width="4" stroke-linecap="round"/>
  <path class="m m-smile" d="M134 148q16 16 32 0" fill="none" stroke="#3b2416" stroke-width="4" stroke-linecap="round"/>
  <path class="m m-grr" d="M136 156q14-10 28 0" fill="none" stroke="#3b2416" stroke-width="4" stroke-linecap="round"/>
  <g class="m m-open">
    <ellipse cx="150" cy="156" rx="14" ry="11" fill="#4a1f1a" stroke="#3b2416" stroke-width="3"/>
    <ellipse cx="150" cy="161" rx="8" ry="4" fill="#d96b6b"/>
  </g>
</svg>
""".strip()


TINCHO_SVG_CSS = """
.tn-svg { overflow: visible; transform-origin: 50% 90%; filter: drop-shadow(0 12px 24px rgba(0, 0, 0, 0.45)); }
.tn-svg .e, .tn-svg .b, .tn-svg .m, .tn-svg .x { display: none; }
.tn-svg[data-mood="happy"] .e-open, .tn-svg[data-mood="happy"] .b-happy, .tn-svg[data-mood="happy"] .blush,
.tn-svg[data-mood="ask"] .e-open, .tn-svg[data-mood="ask"] .b-ask,
.tn-svg[data-mood="worried"] .e-open, .tn-svg[data-mood="worried"] .b-worried, .tn-svg[data-mood="worried"] .sweat,
.tn-svg[data-mood="angry"] .e-angry, .tn-svg[data-mood="angry"] .b-angry,
.tn-svg[data-mood="sad"] .e-sad, .tn-svg[data-mood="sad"] .b-worried { display: inline; }
.tn-svg[data-mouth="closed"] .m-closed, .tn-svg[data-mouth="open"] .m-open { display: inline; }
.tn-svg[data-mood="happy"][data-mouth="closed"] .m-closed,
.tn-svg[data-mood="angry"][data-mouth="closed"] .m-closed { display: none; }
.tn-svg[data-mood="happy"][data-mouth="closed"] .m-smile { display: inline; }
.tn-svg[data-mood="angry"][data-mouth="closed"] .m-grr { display: inline; }
.tn-svg.blink .e-open { display: none; }
.tn-svg.blink .e-blink { display: inline; }
@keyframes tnBob { 50% { transform: translateY(-4px) scale(1.015); } }
@keyframes tnShake { 25% { transform: translateX(-3px) rotate(-1.2deg); } 75% { transform: translateX(3px) rotate(1.2deg); } }
@keyframes tnHappyBounce { 0%, 100% { transform: translateY(0) scale(1); } 45% { transform: translateY(-7px) scale(1.03); } }
.tn-svg.talking { animation: tnBob 0.30s infinite ease-in-out; }
.tn-svg.talking[data-mood="angry"] { animation: tnShake 0.13s infinite; }
.tn-svg.celebrate { animation: tnHappyBounce 0.62s 2 ease-in-out; }
""".strip()


def render_tincho_toast(
    text: str,
    mood: str = "ask",
    hide_ms: int = 8500,
    muted: bool = False,
    badge: str | None = None,
    actions: list[dict] | None = None,
    event_id: int | None = None,
) -> None:
    eid = int(event_id or int(time.time() * 1000))
    payload = {
        "id": eid,
        "text": text,
        "mood": mood,
        "hideMs": int(hide_ms),
        "muted": bool(muted),
        "badge": badge or "",
        "actions": actions or [],
    }
    payload_js = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    svg_js = json.dumps(TINCHO_SVG, ensure_ascii=False).replace("</", "<\\/")
    svg_css_js = json.dumps(TINCHO_SVG_CSS, ensure_ascii=False).replace("</", "<\\/")

    components.html(
        f"""
        <script>
        (function() {{
            const win = window.parent;
            const doc = win.document;
            const cfg = {payload_js};

            if (win.__tinchoLastEventId === cfg.id) return;
            win.__tinchoLastEventId = cfg.id;

            const prev = doc.getElementById("tincho-root");
            if (prev) prev.remove();

            const styleId = "tincho-styles";
            if (!doc.getElementById(styleId)) {{
                const st = doc.createElement("style");
                st.id = styleId;
                st.textContent = {svg_css_js} + `
                    #tincho-root {{
                        position: fixed;
                        right: 22px;
                        bottom: 20px;
                        z-index: 2147482000;
                        width: min(330px, calc(100vw - 28px));
                        display: flex;
                        flex-direction: column;
                        align-items: flex-end;
                        pointer-events: none;
                        opacity: 0;
                        transform: translateY(52px) scale(0.95);
                        transition: transform 0.52s cubic-bezier(0.22, 1.18, 0.36, 1), opacity 0.30s ease;
                        font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
                    }}
                    #tincho-root.in {{
                        opacity: 1;
                        transform: translateY(0) scale(1);
                        pointer-events: auto;
                    }}
                    #tincho-root .tn-bubble {{
                        position: relative;
                        width: 100%;
                        background: #16191D;
                        border: 1px solid #2C333C;
                        border-radius: 14px;
                        padding: 14px 30px 14px 16px;
                        color: #F4F4F0;
                        font-size: 0.9rem;
                        line-height: 1.48;
                        box-shadow: 0 22px 50px rgba(0, 0, 0, 0.64);
                    }}
                    #tincho-root[data-mood="happy"] .tn-bubble {{ border-color: rgba(16, 185, 129, 0.55); }}
                    #tincho-root[data-mood="worried"] .tn-bubble {{ border-color: rgba(245, 158, 11, 0.55); }}
                    #tincho-root[data-mood="angry"] .tn-bubble {{ border-color: rgba(239, 68, 68, 0.62); }}
                    #tincho-root[data-mood="sad"] .tn-bubble {{ border-color: rgba(100, 116, 139, 0.55); }}
                    #tincho-root .tn-bubble::after {{
                        content: "";
                        position: absolute;
                        bottom: -8px;
                        right: 68px;
                        width: 14px;
                        height: 14px;
                        background: #16191D;
                        border-right: 1px solid inherit;
                        border-bottom: 1px solid inherit;
                        border-color: inherit;
                        border-top: 0;
                        border-left: 0;
                        transform: rotate(45deg);
                    }}
                    #tincho-root .tn-head {{
                        display: flex;
                        align-items: center;
                        gap: 8px;
                        margin-bottom: 6px;
                    }}
                    #tincho-root .tn-name {{
                        font-size: 0.72rem;
                        font-weight: 700;
                        text-transform: uppercase;
                        letter-spacing: 0.08em;
                        color: #34D399;
                    }}
                    #tincho-root[data-mood="worried"] .tn-name {{ color: #F59E0B; }}
                    #tincho-root[data-mood="angry"] .tn-name {{ color: #F87171; }}
                    #tincho-root[data-mood="sad"] .tn-name {{ color: #94A3B8; }}
                    #tincho-root .tn-badge {{
                        font-size: 0.72rem;
                        font-family: 'JetBrains Mono', monospace;
                        color: #9CA3AF;
                        background: #20252C;
                        border-radius: 999px;
                        padding: 1px 8px;
                    }}
                    #tincho-root .tn-close {{
                        position: absolute;
                        top: 8px;
                        right: 8px;
                        background: transparent;
                        border: 0;
                        color: #8E95A0;
                        font-size: 18px;
                        line-height: 1;
                        cursor: pointer;
                        padding: 4px 6px;
                        border-radius: 6px;
                    }}
                    #tincho-root .tn-close:hover {{ color: #F4F4F0; background: #22272E; }}
                    #tincho-root .tn-text {{
                        min-height: 40px;
                        color: #E5E7EB;
                    }}
                    #tincho-root .tn-actions {{
                        display: flex;
                        gap: 8px;
                        margin-top: 12px;
                        opacity: 0;
                        transform: translateY(6px);
                        transition: opacity 0.28s ease, transform 0.28s ease;
                    }}
                    #tincho-root .tn-actions.show {{
                        opacity: 1;
                        transform: translateY(0);
                    }}
                    #tincho-root .tn-btn {{
                        flex: 1;
                        border-radius: 8px;
                        padding: 8px 10px;
                        font-size: 0.81rem;
                        font-weight: 600;
                        cursor: pointer;
                        font-family: inherit;
                        border: 1px solid transparent;
                        transition: background 0.15s ease, border-color 0.15s ease, transform 0.12s ease;
                    }}
                    #tincho-root .tn-btn:active {{ transform: scale(0.97); }}
                    #tincho-root .tn-btn-pri {{
                        background: #10B981;
                        color: #08120E;
                    }}
                    #tincho-root .tn-btn-pri:hover {{ background: #34D399; }}
                    #tincho-root .tn-btn-warn {{
                        background: #22272E;
                        color: #FCA5A5;
                        border-color: rgba(239, 68, 68, 0.35);
                    }}
                    #tincho-root .tn-btn-warn:hover {{
                        background: rgba(239, 68, 68, 0.16);
                        border-color: rgba(239, 68, 68, 0.65);
                    }}
                    #tincho-root .tn-char {{
                        width: 148px;
                        margin-top: 10px;
                        margin-right: 4px;
                    }}
                    #tincho-root .tn-svg {{ width: 148px; height: auto; display: block; }}
                    @media (prefers-reduced-motion: reduce) {{
                        #tincho-root {{ transition: opacity 0.25s; }}
                        #tincho-root .tn-svg.talking {{ animation: none !important; }}
                    }}
                `;
                doc.head.appendChild(st);
            }}

            const root = doc.createElement("div");
            root.id = "tincho-root";
            root.dataset.mood = cfg.mood;

            const badgeHtml = cfg.badge ? `<span class="tn-badge"></span>` : "";
            const actionsHtml = cfg.actions.length
                ? `<div class="tn-actions">${{cfg.actions.map((a, i) =>
                    `<button class="tn-btn ${{a.kind === 'warn' ? 'tn-btn-warn' : 'tn-btn-pri'}}" data-action-idx="${{i}}" data-tour-btn="1">${{a.label}}</button>`
                ).join("")}}</div>`
                : "";

            root.innerHTML = `
                <div class="tn-bubble">
                    <button class="tn-close" aria-label="Cerrar" data-tour-btn="1">×</button>
                    <div class="tn-head"><span class="tn-name">Tincho</span>${{badgeHtml}}</div>
                    <div class="tn-text"></div>
                    ${{actionsHtml}}
                </div>
                <div class="tn-char">${{{svg_js}}}</div>
            `;
            if (cfg.badge) {{
                root.querySelector(".tn-badge").textContent = cfg.badge;
            }}
            doc.body.appendChild(root);

            const svg = root.querySelector(".tn-svg");
            const out = root.querySelector(".tn-text");
            const actsEl = root.querySelector(".tn-actions");
            svg.dataset.mood = cfg.mood;

            const ESCALA = [392, 440, 523.25, 587.33, 659.25, 783.99];
            const OFFSET = {{ happy: 1.22, ask: 1.0, worried: 0.88, angry: 0.76, sad: 0.80 }};
            const reduce = win.matchMedia("(prefers-reduced-motion: reduce)").matches;
            const wait = ms => new Promise(r => setTimeout(r, ms));
            let alive = true, ultima = -1;

            const blink = setInterval(() => {{
                if (!alive || svg.classList.contains("talking")) return;
                svg.classList.add("blink");
                setTimeout(() => svg.classList.remove("blink"), 140);
            }}, 3200);

            function isMuted() {{
                if (cfg.muted) return true;
                if (win.__platappAudio && typeof win.__platappAudio.isMuted === "function") {{
                    return win.__platappAudio.isMuted();
                }}
                return false;
            }}

            function speakBlip() {{
                if (isMuted() || reduce) return;
                try {{
                    const AC = win.AudioContext || win.webkitAudioContext;
                    win.__tinchoCtx = win.__tinchoCtx || new AC();
                    const c = win.__tinchoCtx;
                    if (c.state === "suspended") c.resume().catch(() => {{}});
                    let i;
                    do {{ i = Math.floor(Math.random() * ESCALA.length); }} while (i === ultima);
                    ultima = i;
                    const f = ESCALA[i] * (OFFSET[cfg.mood] || 1.0);
                    const t = c.currentTime;
                    const o = c.createOscillator(), g = c.createGain();
                    o.type = "sine";
                    o.frequency.setValueAtTime(f, t);
                    o.frequency.exponentialRampToValueAtTime(f * 1.04, t + 0.085);
                    g.gain.setValueAtTime(0.0001, t);
                    g.gain.exponentialRampToValueAtTime(0.032, t + 0.014);
                    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.105);
                    o.connect(g).connect(c.destination);
                    o.start(t);
                    o.stop(t + 0.115);
                }} catch (_) {{}}
            }}

            function close() {{
                if (!alive) return;
                alive = false;
                clearInterval(blink);
                root.classList.remove("in");
                setTimeout(() => root.remove(), 460);
            }}

            root.querySelector(".tn-close").onclick = () => {{
                if (win.__platappAudio) win.__platappAudio.play("tap");
                close();
            }};

            if (actsEl) {{
                actsEl.querySelectorAll("button").forEach(btn => {{
                    btn.onclick = () => {{
                        const a = cfg.actions[Number(btn.dataset.actionIdx)];
                        if (win.__platappAudio) win.__platappAudio.play("step");
                        close();
                        if (a && a.targetLabel) {{
                            setTimeout(() => {{
                                const targetBtn = Array.from(doc.querySelectorAll("button")).find(
                                    b => !b.getAttribute("data-tour-btn") && (b.innerText || "").trim() === a.targetLabel
                                );
                                if (targetBtn) targetBtn.click();
                            }}, 120);
                        }}
                    }};
                }});
            }}

            (async () => {{
                await wait(70);
                if (!alive) return;
                root.classList.add("in");
                await wait(360);
                if (!alive) return;
                svg.classList.add("talking");
                let open = false, n = 0;
                for (const ch of cfg.text) {{
                    if (!alive) return;
                    out.textContent += ch;
                    if (/\\s/.test(ch)) {{
                        open = false;
                    }} else {{
                        open = !open;
                        if (n++ % 2 === 0) speakBlip();
                    }}
                    svg.dataset.mouth = open ? "open" : "closed";
                    await wait(/[.,!?¿¡…]/.test(ch) ? 185 : 34);
                }}
                svg.dataset.mouth = "closed";
                svg.classList.remove("talking");
                if (actsEl) actsEl.classList.add("show");
                if (cfg.hideMs > 0 && !cfg.actions.length) {{
                    await wait(cfg.hideMs);
                    if (alive) close();
                }}
            }})();
        }})();
        </script>
        """,
        height=0,
    )


def render_streak_stage_overlay(
    event_type: str,
    racha_dias: int,
    nivel_nombre: str,
    color_outer: str,
    color_inner: str,
    glow: str,
    tincho_text: str,
    muted: bool = False,
    event_id: int | None = None,
) -> None:
    eid = int(event_id or int(time.time() * 1000))
    payload = {
        "id": eid,
        "type": event_type,
        "dias": int(racha_dias),
        "nivel": nivel_nombre,
        "outer": color_outer,
        "inner": color_inner,
        "glow": glow,
        "text": tincho_text,
        "muted": bool(muted),
    }
    payload_js = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    svg_js = json.dumps(TINCHO_SVG, ensure_ascii=False).replace("</", "<\\/")
    svg_css_js = json.dumps(TINCHO_SVG_CSS, ensure_ascii=False).replace("</", "<\\/")

    components.html(
        f"""
        <script>
        (function() {{
            const win = window.parent;
            const doc = win.document;
            const cfg = {payload_js};

            if (win.__tinchoLastStageId === cfg.id) return;
            win.__tinchoLastStageId = cfg.id;

            const oldStage = doc.getElementById("tincho-stage-root");
            if (oldStage) oldStage.remove();
            const oldToast = doc.getElementById("tincho-root");
            if (oldToast) oldToast.remove();

            const styleId = "tincho-stage-styles";
            if (!doc.getElementById(styleId)) {{
                const st = doc.createElement("style");
                st.id = styleId;
                st.textContent = {svg_css_js} + `
                    #tincho-stage-root {{
                        position: fixed;
                        inset: 0;
                        z-index: 2147483100;
                        background: rgba(7, 9, 11, 0.80);
                        backdrop-filter: blur(7px);
                        -webkit-backdrop-filter: blur(7px);
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        padding: 20px;
                        opacity: 0;
                        transition: opacity 0.30s ease;
                        font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
                    }}
                    #tincho-stage-root.in {{ opacity: 1; }}
                    .ts-panel {{
                        position: relative;
                        width: min(440px, 100%);
                        background: #16191D;
                        border: 1px solid #2C333C;
                        border-radius: 18px;
                        padding: 28px 26px 24px 26px;
                        text-align: center;
                        box-shadow: 0 28px 70px rgba(0, 0, 0, 0.72);
                        transform: translateY(20px) scale(0.95);
                        transition: transform 0.48s cubic-bezier(0.22, 1.18, 0.36, 1);
                        overflow: hidden;
                    }}
                    #tincho-stage-root.in .ts-panel {{ transform: translateY(0) scale(1); }}
                    .ts-glow {{
                        position: absolute;
                        top: -40px;
                        left: 50%;
                        width: 260px;
                        height: 200px;
                        transform: translateX(-50%);
                        border-radius: 50%;
                        filter: blur(50px);
                        opacity: 0.34;
                        pointer-events: none;
                    }}
                    .ts-flame-wrap {{
                        position: relative;
                        height: 112px;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        margin-bottom: 10px;
                    }}
                    .ts-flame {{
                        transform-origin: 50% 85%;
                    }}
                    @keyframes tsIgnite {{
                        0% {{ transform: scale(0.35); opacity: 0; }}
                        55% {{ transform: scale(1.18); opacity: 1; }}
                        100% {{ transform: scale(1); opacity: 1; }}
                    }}
                    @keyframes tsExtinguish {{
                        0% {{ transform: scale(1.04); filter: saturate(1.2); opacity: 1; }}
                        30% {{ transform: scale(0.94) rotate(-3deg); opacity: 0.75; }}
                        60% {{ transform: scale(1.0) rotate(2deg); opacity: 0.9; }}
                        100% {{ transform: scale(0.82); filter: saturate(0) brightness(0.78); opacity: 0.85; }}
                    }}
                    .ts-flame.ignite {{ animation: tsIgnite 0.65s cubic-bezier(0.22, 1.22, 0.36, 1) forwards; }}
                    .ts-flame.extinguish {{ animation: tsExtinguish 1.05s ease forwards; }}
                    .ts-spark {{
                        position: absolute;
                        width: 6px;
                        height: 6px;
                        border-radius: 50%;
                        opacity: 0;
                        pointer-events: none;
                    }}
                    @keyframes tsBurst {{
                        0% {{ transform: translate(0, 0) scale(1); opacity: 0.95; }}
                        100% {{ transform: translate(var(--tx), var(--ty)) scale(0.15); opacity: 0; }}
                    }}
                    @keyframes tsSmoke {{
                        0% {{ transform: translate(0, 0) scale(0.7); opacity: 0.55; }}
                        100% {{ transform: translate(var(--tx), -54px) scale(2.1); opacity: 0; }}
                    }}
                    .ts-eyebrow {{
                        font-size: 0.74rem;
                        font-weight: 700;
                        text-transform: uppercase;
                        letter-spacing: 0.1em;
                        margin-bottom: 4px;
                    }}
                    .ts-days {{
                        font-family: 'JetBrains Mono', monospace;
                        font-size: 2.15rem;
                        font-weight: 700;
                        color: #F4F4F0;
                        line-height: 1.1;
                        margin-bottom: 6px;
                    }}
                    .ts-pill {{
                        display: inline-block;
                        border-radius: 999px;
                        padding: 3px 12px;
                        font-size: 0.78rem;
                        font-weight: 600;
                        margin-bottom: 18px;
                    }}
                    .ts-tincho-row {{
                        display: flex;
                        align-items: flex-end;
                        gap: 12px;
                        text-align: left;
                        background: #121518;
                        border: 1px solid #242930;
                        border-radius: 12px;
                        padding: 12px 14px;
                        margin-bottom: 18px;
                        opacity: 0;
                        transform: translateY(14px);
                        transition: opacity 0.4s ease, transform 0.4s cubic-bezier(0.22, 1.12, 0.36, 1);
                    }}
                    .ts-tincho-row.in {{ opacity: 1; transform: translateY(0); }}
                    .ts-tincho-row .tn-svg {{ width: 92px; height: auto; flex-shrink: 0; }}
                    .ts-speech-name {{
                        font-size: 0.72rem;
                        font-weight: 700;
                        text-transform: uppercase;
                        letter-spacing: 0.08em;
                        color: #34D399;
                        margin-bottom: 4px;
                    }}
                    .ts-speech {{
                        font-size: 0.87rem;
                        color: #D1D5DB;
                        line-height: 1.46;
                        min-height: 40px;
                    }}
                    .ts-cta {{
                        width: 100%;
                        border: 0;
                        border-radius: 10px;
                        padding: 11px 16px;
                        font-size: 0.9rem;
                        font-weight: 700;
                        cursor: pointer;
                        font-family: inherit;
                        background: #10B981;
                        color: #08120E;
                        transition: background 0.15s ease, transform 0.12s ease;
                    }}
                    .ts-cta:hover {{ background: #34D399; }}
                    .ts-cta:active {{ transform: scale(0.98); }}
                    .ts-cta.lost {{
                        background: #22272E;
                        color: #F4F4F0;
                        border: 1px solid #353D47;
                    }}
                    .ts-cta.lost:hover {{ background: #2D343E; }}
                `;
                doc.head.appendChild(st);
            }}

            const isUp = cfg.type === "level_up";
            const mood = isUp ? "happy" : "sad";
            const flameOuter = isUp ? cfg.outer : "#64748B";
            const flameInner = isUp ? cfg.inner : "#94A3B8";
            const flameStartOuter = isUp ? cfg.outer : "#F97316";
            const flameStartInner = isUp ? cfg.inner : "#FED7AA";

            const root = doc.createElement("div");
            root.id = "tincho-stage-root";
            root.innerHTML = `
                <div class="ts-panel" style="border-color:${{isUp ? cfg.outer : '#2C333C'}};">
                    <div class="ts-glow" style="background:${{flameOuter}};"></div>
                    <div class="ts-flame-wrap" id="ts-flame-wrap">
                        <svg class="ts-flame ${{isUp ? 'ignite' : 'extinguish'}}" width="92" height="92" viewBox="0 0 64 64" fill="none"
                             style="filter: drop-shadow(0 0 18px ${{cfg.glow}});">
                            <path class="ts-f-outer" d="M33 4C33 4 49 17 49 35C49 47 41 58 32 58C21 58 15 48 15 37C15 28 21 21 24 18C24 23 26 26 28 26C26 17 33 4 33 4Z" fill="${{flameStartOuter}}"/>
                            <path class="ts-f-inner" d="M33 22C33 22 42 30 42 40C42 48 37 54 32 54C26 54 22 48 22 41C22 36 26 31 28 29C28 32 29 34 31 34C30 29 33 22 33 22Z" fill="${{flameStartInner}}"/>
                        </svg>
                    </div>
                    <div class="ts-eyebrow" style="color:${{isUp ? cfg.inner : '#94A3B8'}};">
                        ${{isUp ? 'Nuevo nivel de racha' : 'Racha reiniciada'}}
                    </div>
                    <div class="ts-days">${{cfg.dias}} ${{cfg.dias === 1 ? 'día' : 'días'}}</div>
                    <div class="ts-pill" style="background:${{cfg.glow}};color:${{flameInner}};border:1px solid ${{flameOuter}};">
                        ${{cfg.nivel}}
                    </div>
                    <div class="ts-tincho-row" id="ts-tincho-row">
                        ${{{svg_js}}}
                        <div style="flex:1;">
                            <div class="ts-speech-name" style="color:${{isUp ? '#34D399' : '#94A3B8'}};">Tincho</div>
                            <div class="ts-speech" id="ts-speech"></div>
                        </div>
                    </div>
                    <button class="ts-cta ${{isUp ? '' : 'lost'}}" id="ts-cta" data-tour-btn="1">
                        ${{isUp ? '¡A seguir así!' : 'Arrancar de nuevo'}}
                    </button>
                </div>
            `;
            doc.body.appendChild(root);

            const wrap = root.querySelector("#ts-flame-wrap");
            const row = root.querySelector("#ts-tincho-row");
            const speech = root.querySelector("#ts-speech");
            const svg = root.querySelector(".tn-svg");
            svg.dataset.mood = mood;

            if (isUp) {{
                for (let i = 0; i < 12; i++) {{
                    const sp = doc.createElement("span");
                    sp.className = "ts-spark";
                    const angle = (Math.PI * 2 * i) / 12;
                    const dist = 54 + (i % 3) * 14;
                    sp.style.background = i % 2 === 0 ? cfg.outer : cfg.inner;
                    sp.style.setProperty("--tx", `${{Math.cos(angle) * dist}}px`);
                    sp.style.setProperty("--ty", `${{Math.sin(angle) * dist}}px`);
                    sp.style.animation = `tsBurst 0.85s ${{0.14 + (i % 4) * 0.04}}s cubic-bezier(0.16, 1, 0.3, 1) forwards`;
                    wrap.appendChild(sp);
                }}
            }} else {{
                for (let i = 0; i < 5; i++) {{
                    const sm = doc.createElement("span");
                    sm.className = "ts-spark";
                    sm.style.width = "10px";
                    sm.style.height = "10px";
                    sm.style.background = "rgba(148, 163, 184, 0.45)";
                    sm.style.setProperty("--tx", `${{(i - 2) * 14}}px`);
                    sm.style.animation = `tsSmoke 1.2s ${{0.28 + i * 0.12}}s ease-out forwards`;
                    wrap.appendChild(sm);
                }}
                setTimeout(() => {{
                    const fo = root.querySelector(".ts-f-outer");
                    const fi = root.querySelector(".ts-f-inner");
                    if (fo) fo.setAttribute("fill", "#64748B");
                    if (fi) fi.setAttribute("fill", "#94A3B8");
                }}, 520);
            }}

            const ESCALA = [392, 440, 523.25, 587.33, 659.25, 783.99];
            const pitch = isUp ? 1.22 : 0.78;
            const wait = ms => new Promise(r => setTimeout(r, ms));
            let alive = true, ultima = -1;

            function isMuted() {{
                if (cfg.muted) return true;
                if (win.__platappAudio && typeof win.__platappAudio.isMuted === "function") {{
                    return win.__platappAudio.isMuted();
                }}
                return false;
            }}

            function playStageSound() {{
                if (isMuted()) return;
                if (win.__platappAudio) {{
                    win.__platappAudio.play(isUp ? "complete" : "flame_reset");
                }}
            }}

            function speakBlip() {{
                if (isMuted()) return;
                try {{
                    const AC = win.AudioContext || win.webkitAudioContext;
                    win.__tinchoCtx = win.__tinchoCtx || new AC();
                    const c = win.__tinchoCtx;
                    if (c.state === "suspended") c.resume().catch(() => {{}});
                    let i;
                    do {{ i = Math.floor(Math.random() * ESCALA.length); }} while (i === ultima);
                    ultima = i;
                    const f = ESCALA[i] * pitch;
                    const t = c.currentTime;
                    const o = c.createOscillator(), g = c.createGain();
                    o.type = "sine";
                    o.frequency.setValueAtTime(f, t);
                    o.frequency.exponentialRampToValueAtTime(f * 1.04, t + 0.085);
                    g.gain.setValueAtTime(0.0001, t);
                    g.gain.exponentialRampToValueAtTime(0.030, t + 0.014);
                    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.105);
                    o.connect(g).connect(c.destination);
                    o.start(t);
                    o.stop(t + 0.115);
                }} catch (_) {{}}
            }}

            function close() {{
                if (!alive) return;
                alive = false;
                root.classList.remove("in");
                setTimeout(() => root.remove(), 300);
            }}

            root.querySelector("#ts-cta").onclick = () => {{
                if (win.__platappAudio) win.__platappAudio.play("tap");
                close();
            }};

            (async () => {{
                await wait(60);
                if (!alive) return;
                root.classList.add("in");
                playStageSound();
                await wait(440);
                if (!alive) return;
                row.classList.add("in");
                if (isUp) svg.classList.add("celebrate");
                await wait(240);
                if (!alive) return;
                svg.classList.add("talking");
                let open = false, n = 0;
                for (const ch of cfg.text) {{
                    if (!alive) return;
                    speech.textContent += ch;
                    if (/\\s/.test(ch)) {{
                        open = false;
                    }} else {{
                        open = !open;
                        if (n++ % 2 === 0) speakBlip();
                    }}
                    svg.dataset.mouth = open ? "open" : "closed";
                    await wait(/[.,!?¿¡…]/.test(ch) ? 185 : 34);
                }}
                svg.dataset.mouth = "closed";
                svg.classList.remove("talking");
            }})();
        }})();
        </script>
        """,
        height=0,
    )
