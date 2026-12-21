"""Rehla design system (Nile & Pyramid palette) for Streamlit: palette, fonts and CSS overrides."""

NILE = "#173B43"
NILE2 = "#24525C"
GOLD = "#C49A48"
PAPYRUS = "#F4EBDD"
CARD = "#FFFCF6"
TERRA = "#B96843"
INK = "#263238"
SOFT = "#5A676C"
MIST = "#DCE8E5"
SAND = "#E5D9C7"
SAND2 = "#EFE5D4"
TEAL = "#2A8C8C"
OK, OKBG = "#3F6F4C", "#E3EFE5"
WARN, WARNBG = "#7A5410", "#F7EBD1"
BAD, BADBG = "#9C3426", "#F8E2DD"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700&family=Cinzel:wght@500;600&display=swap');
html, body, [data-testid="stAppViewContainer"], button, input, textarea, select {{ font-family: 'DM Sans', sans-serif; }}
[data-testid="stIconMaterial"], span[class*="material"] {{ font-family: 'Material Symbols Rounded' !important; }}
[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ padding-top: 1.6rem !important; padding-bottom: 3rem; max-width: 1400px; }}
h1, h2, h3 {{ color: {NILE}; font-weight: 700; letter-spacing: -.3px; }}

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {{ width: 268px !important; min-width: 268px !important; }}
section[data-testid="stSidebar"] > div {{ padding-top: .4rem; }}
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] span, section[data-testid="stSidebar"] label {{ color: #D7E6E3; }}
.nb-brand {{ display:flex; gap:12px; align-items:center; padding: 4px 4px 18px; border-bottom: 1px solid rgba(255,255,255,.1); margin-bottom: 10px; }}
.nb-brand-name {{ font-family: 'Cinzel', serif; font-weight: 600; font-size: 25px; letter-spacing: .06em; color: {GOLD} !important; line-height: 1.1; }}
.nb-brand-sub {{ font-size: 11.5px; color: #A9C3BF !important; margin-top: 4px; }}
.nb-online {{ display:flex; align-items:center; gap:8px; font-size:12px; color:#A9C3BF !important; padding: 0 6px 4px; }}
.nb-online i {{ width:8px; height:8px; border-radius:50%; display:block; }}
.nb-menu-h {{ font-size:12px; color:#8FAEA9 !important; padding: 10px 6px 2px; }}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a {{ border-radius: 10px; padding: 7px 10px; border-left: 4px solid transparent; }}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {{ background: rgba(255,255,255,.06); }}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"],
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[data-active="true"] {{ background: {NILE2}; border-left-color: {GOLD}; }}
section[data-testid="stSidebar"] [data-testid="stPageLink"] p {{ font-size: 14.5px; color: #E2ECEA !important; }}
section[data-testid="stSidebar"] [data-testid="stPageLink"] span {{ color: #E2ECEA !important; }}
.nb-foot {{ background: rgba(255,255,255,.06); border-radius: 12px; padding: 12px 14px; font-size: 12px; color: #B9CFCB !important; line-height: 1.55; margin-top: 18px; }}
.nb-foot b {{ color: #fff !important; font-weight: 600; }}
section[data-testid="stSidebar"] .stButton button {{ background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.16); color: #F2F5F9; }}
section[data-testid="stSidebar"] .stButton button:hover {{ border-color: {GOLD}; color: #fff; }}

/* ---------- header ---------- */
.nb-top {{ display:flex; justify-content:space-between; align-items:center; gap: 16px; margin-bottom: 6px; }}
.nb-title {{ font-size: 28px; font-weight: 700; color: {NILE}; letter-spacing: -.3px; line-height: 1.15; }}
.nb-sub {{ font-size: 14.5px; color: {SOFT}; margin-top: 3px; }}
.nb-status {{ display:flex; align-items:center; gap:8px; font-size:13px; font-weight:600; padding: 8px 14px; border-radius: 99px; background:{OKBG}; color:{OK}; white-space: nowrap; }}
.nb-status i {{ width:8px; height:8px; border-radius:50%; background: currentColor; display:block; }}
.nb-status.wait {{ background:{GOLD}; color:{INK}; }}

/* ---------- buttons ---------- */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{ border-radius: 10px; font-weight: 600; min-height: 42px; }}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {{ color: {INK} !important; font-weight: 700; border: none; }}
.stButton button[kind="primary"]:hover {{ background: #B78C3C; color: {INK}; }}
.stButton button[kind="secondary"] {{ background: {CARD}; color: {NILE}; border: 1.5px solid #C9D6D3; }}
.stButton button[kind="secondary"]:hover {{ border-color: {NILE}; color: {NILE}; }}
[class*="st-key-teal"] button {{ background: {NILE} !important; color: #fff !important; border: none !important; }}
[class*="st-key-teal"] button:hover {{ background: {NILE2} !important; }}
[class*="st-key-danger"] button {{ color: {BAD} !important; border-color: #E2B8B0 !important; }}

/* ---------- cards / containers ---------- */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [class*="st-key-card"]),
[class*="st-key-card"] {{ background: {CARD}; border: 1px solid {SAND}; border-radius: 14px;
  box-shadow: 0 1px 2px rgba(23,59,67,.04), 0 6px 18px rgba(23,59,67,.05); padding: 16px 18px; }}
[class*="st-key-mist"] {{ background: {MIST}; border: 1px solid #C9DAD6; border-radius: 14px; padding: 14px 18px; }}
.nb-h {{ font-size: 16px; font-weight: 700; color: {NILE}; margin: 0 0 4px; }}
.nb-muted {{ color: {SOFT}; font-size: 13px; }}
.ill, .nb-ill {{ display:block; width:100%; }}
.nb-chip {{ display:inline-flex; align-items:center; gap:6px; padding: 4px 11px; border-radius: 99px; font-size: 12.5px; font-weight: 500;
  background: {SAND2}; color: {INK}; white-space: nowrap; margin: 0 4px 4px 0; }}
.nb-chip.mist {{ background:{MIST}; color:{NILE}; border-radius: 6px; }}
.nb-chip.route {{ background:{NILE}; color:#fff; border-radius: 6px; font-weight: 600; }}
.nb-chip.ok {{ background:{OKBG}; color:{OK}; font-weight:600; }}
.nb-chip.warn {{ background:{WARNBG}; color:{WARN}; font-weight:600; }}
.nb-chip.bad {{ background:{BADBG}; color:{BAD}; font-weight:600; }}
.nb-place-name {{ font-weight: 700; font-size: 14.5px; color: {INK}; margin-top: 8px; line-height: 1.25; }}
.nb-tab {{ font-variant-numeric: tabular-nums; }}

/* hero */
.nb-hero {{ position: relative; height: 250px; border-radius: 14px; overflow: hidden; margin-bottom: 4px; }}
.nb-hero .bg {{ position:absolute; inset:0; }}
.nb-hero .shade {{ position:absolute; inset:0; background: linear-gradient(90deg, rgba(23,59,67,.93) 0%, rgba(23,59,67,.8) 42%, rgba(23,59,67,0) 74%); }}
.nb-hero .txt {{ position:absolute; left: 36px; top: 34px; width: 560px; color: #fff; }}
.nb-hero .eyebrow {{ color: #E3C27F; font-weight: 600; font-size: 14px; }}
.nb-hero .big {{ font-size: 38px; font-weight: 700; letter-spacing: -.5px; margin: 6px 0 8px; color: #fff; }}
.nb-hero .p {{ font-size: 15.5px; color: #D8E6E3; line-height: 1.5; }}

/* steps */
.nb-steps {{ display:flex; gap: 10px; align-items:center; background:{CARD}; border:1px solid {SAND}; border-radius: 14px; padding: 12px 18px; margin-bottom: 8px; flex-wrap: wrap; }}
.nb-step {{ display:flex; align-items:center; gap:9px; font-size: 13.5px; color: {SOFT}; }}
.nb-step b {{ width:26px; height:26px; border-radius:50%; display:grid; place-items:center; font-size:12.5px; background:{SAND2}; color:{SOFT}; }}
.nb-step.done b {{ background:{MIST}; color:{NILE}; }}
.nb-step.on {{ color:{NILE}; font-weight: 700; }}
.nb-step.on b {{ background:{NILE}; color:#fff; }}
.nb-step.wait b {{ background:{GOLD}; color:{INK}; }}
.nb-stepline {{ width: 30px; height: 2px; background:{SAND}; }}

/* day rail */
.nb-day {{ padding: 14px 0; border-top: 1px solid {SAND}; }}
.nb-day:first-child {{ border-top: none; padding-top: 4px; }}
.nb-dayhead {{ display:flex; align-items:center; gap: 14px; }}
.nb-dayname {{ font-weight: 700; color: {NILE}; font-size: 15px; width: 150px; flex: none; }}
.nb-bar {{ flex:1; height:7px; background:{SAND2}; border-radius:4px; position:relative; }}
.nb-bar .f {{ position:absolute; left:0; top:0; height:7px; border-radius:4px; background:{TEAL}; }}
.nb-bar .f.over {{ background:{BAD}; }}
.nb-bar .lim {{ position:absolute; top:-4px; width:2px; height:15px; background:{INK}; opacity:.5; }}
.nb-hrs {{ width: 96px; text-align:right; font-size: 12.5px; color:{SOFT}; font-variant-numeric: tabular-nums; }}
.nb-move {{ display:flex; gap:10px; align-items:center; padding: 8px 12px; background:{MIST}; border-radius: 9px; color:{NILE}; font-size: 13px; font-weight: 500; margin-top: 10px; }}
.nb-act {{ display:flex; gap: 12px; align-items:center; margin-top: 10px; }}
.nb-act .th {{ width: 84px; flex: none; }}
.nb-act .nm {{ font-weight: 600; font-size: 14px; }}
.nb-act .pr {{ font-size: 12.5px; font-weight: 600; white-space: nowrap; }}

/* checks */
.nb-check {{ display:flex; gap:10px; align-items:flex-start; padding: 10px 12px; border-radius: 10px; margin-bottom: 8px; }}
.nb-check .t {{ font-weight: 700; font-size: 13.5px; }}
.nb-check .d {{ font-size: 12.5px; color: {INK}; }}
.nb-check.ok {{ background:{OKBG}; }} .nb-check.ok .t {{ color:{OK}; }}
.nb-check.warn {{ background:{WARNBG}; }} .nb-check.warn .t {{ color:{WARN}; }}
.nb-check.bad {{ background:{BADBG}; }} .nb-check.bad .t {{ color:{BAD}; }}

/* nile route trace */
.nb-nile {{ position: relative; padding-left: 4px; }}
.nb-nile .line {{ position:absolute; left: 9.5px; top: 8px; bottom: 16px; width: 3px; border-radius: 2px; background: linear-gradient({TEAL}, {NILE}); }}
.nb-stop {{ display:flex; gap: 14px; padding-bottom: 12px; align-items:flex-start; position: relative; }}
.nb-stop .dot {{ width: 13px; height: 13px; border-radius: 50%; border: 3px solid {TEAL}; background: #fff; margin-top: 3px; flex: none; z-index: 1; }}
.nb-stop.route .dot {{ background:{NILE}; border-color:{NILE}; }}
.nb-stop.loop .dot {{ background:{GOLD}; border-color:{GOLD}; }}
.nb-stop.pause .dot {{ border-color:{GOLD}; width: 15px; height: 15px; }}
.nb-stop.bad .dot {{ border-color:{BAD}; }}
.nb-stop.ok .dot {{ border-color:{OK}; }}
.nb-stop .w {{ flex: 1; font-size: 13.5px; }}
.nb-stop .w b {{ color: {INK}; }}
.nb-stop.loop .w b, .nb-stop.pause .w b {{ color: {WARN}; }}
.nb-stop.bad .w b {{ color: {BAD}; }}
.nb-stop .n {{ font-size: 12px; color: #7C8B8E; }}
.nb-stop .ms {{ font-size: 12px; color: {SOFT}; font-variant-numeric: tabular-nums; }}

/* chat */
[data-testid="stChatMessage"] {{ background: transparent; }}
[data-testid="stChatMessageContent"] {{ font-size: 14.8px; line-height: 1.6; }}
[data-testid="stChatInput"] textarea {{ font-family: 'DM Sans', sans-serif; }}

/* kpi */
.nb-kpi .l {{ font-size: 12.5px; color: {SOFT}; }}
.nb-kpi .v {{ font-size: 24px; font-weight: 700; color: {NILE}; font-variant-numeric: tabular-nums; line-height: 1.25; margin: 2px 0; }}
.nb-kpi .s {{ font-size: 12.5px; color: {SOFT}; }}
[data-testid="stMetric"] {{ background: {CARD}; border: 1px solid {SAND}; border-radius: 14px; padding: 14px 18px; }}
[data-testid="stMetricValue"] {{ color: {NILE}; font-weight: 700; }}

.nb-empty {{ text-align: center; padding: 40px 20px; color: {SOFT}; }}
.nb-empty .h {{ font-size: 18px; font-weight: 700; color: {NILE}; margin: 10px 0 4px; }}
@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
</style>
"""
