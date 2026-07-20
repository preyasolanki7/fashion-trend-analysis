# dashboard/app.py — Fashion Brand Intelligence Dashboard
# Complete final version

import json, os, sys
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import dash
from dash import dcc, html, Input, Output
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
import pandas as pd

from config import DATA_PROCESSED, DASHBOARD_PORT, DASHBOARD_DEBUG

# ── Load data ──────────────────────────────────────────────────────
def load_json(filename):
    path = os.path.join(DATA_PROCESSED, filename)
    if not os.path.exists(path): return []
    with open(path, encoding="utf-8") as f: return json.load(f)

def load_data():
    t  = load_json("trends.json")
    g  = load_json("trend_growth.json")
    b  = load_json("brand_intelligence.json")
    ir = load_json("insights.json")
    o  = load_json("outfits.json")
    a  = load_json("articles_with_trends.json")
    ins = ir.get("insights", [])        if isinstance(ir, dict) else []
    rec = ir.get("recommendations", []) if isinstance(ir, dict) else []
    return t, g, b, ins, rec, o, a

trends, growth_data, brand_data, insights, recommendations, outfits, articles = load_data()

# ── Palette ────────────────────────────────────────────────────────
C = {
    "bg":       "#FDF8F3",
    "surface":  "#FFFFFF",
    "surface2": "#FAF5EF",
    "ink":      "#1C1712",
    "muted":    "#8A7E72",
    "faint":    "#F0E9DF",
    "border":   "#E8DDD0",
    "rose":     "#C9726A",
    "rose_lt":  "#F7ECEB",
    "terra":    "#C4845A",
    "terra_lt": "#F7EDE4",
    "sage":     "#5A8A6A",
    "sage_lt":  "#E4F0E8",
    "slate":    "#5A6E8A",
    "slate_lt": "#E4EBF4",
    "gold":     "#B8924A",
    "gold_lt":  "#F5EDD8",
    "plum":     "#7A5A8A",
    "plum_lt":  "#EDE4F4",
}

STATUS_C  = {"Emerging": C["sage"],  "Stable": C["slate"],  "Declining": C["rose"]}
STATUS_BG = {"Emerging": C["sage_lt"],"Stable": C["slate_lt"],"Declining": C["rose_lt"]}

CHART_PAL = [
    C["terra"], C["sage"], C["slate"], C["rose"], C["gold"], C["plum"],
    "#A0826A","#6A8A7A","#7A8AAA","#AA7A7A","#C4A87A","#8A7AAA",
]

SERIF = "'Playfair Display', Georgia, 'Times New Roman', serif"
SANS  = "'Helvetica Neue', Helvetica, Arial, sans-serif"

# ── Shared styles ──────────────────────────────────────────────────
def card(extra=None):
    base = {
        "background":   C["surface"],
        "border":       f"1px solid {C['border']}",
        "borderRadius": "16px",
        "padding":      "24px",
        "marginBottom": "16px",
        "boxShadow":    "0 2px 12px rgba(0,0,0,0.04)",
    }
    if extra: base.update(extra)
    return base

LABEL = {
    "fontFamily":    SANS,
    "fontSize":      "10px",
    "fontWeight":    "700",
    "letterSpacing": "0.12em",
    "textTransform": "uppercase",
    "color":         C["muted"],
    "marginBottom":  "16px",
}
DIV = {"borderBottom": f"1px solid {C['faint']}", "margin": "14px 0"}

def pill(text, fg, bg, size="9px"):
    return html.Span(text, style={
        "fontFamily":    SANS, "fontSize": size, "fontWeight": "700",
        "letterSpacing": "0.09em", "textTransform": "uppercase",
        "color": fg, "background": bg,
        "padding": "3px 10px", "borderRadius": "20px", "marginRight": "6px",
    })

def status_pill(status):
    return pill(status,
                STATUS_C.get(status, C["slate"]),
                STATUS_BG.get(status, C["slate_lt"]))

def sec(text):
    return html.P(text, style=LABEL)

# ═══════════════════════════════════════════════════════════════════
#  COMPONENTS
# ═══════════════════════════════════════════════════════════════════

def insight_card(ins):
    type_cfg = {
        "emerging":    (C["sage"],  C["sage_lt"],  "Emerging"),
        "declining":   (C["rose"],  C["rose_lt"],  "Declining"),
        "dominant":    (C["slate"], C["slate_lt"], "Dominant"),
        "brand":       (C["gold"],  C["gold_lt"],  "Brand"),
        "material":    (C["terra"], C["terra_lt"], "Material"),
        "opportunity": (C["plum"],  C["plum_lt"],  "Opportunity"),
    }
    bar_c, bg, tlabel = type_cfg.get(
        ins.get("type", "dominant"),
        (C["slate"], C["slate_lt"], "Insight")
    )
    pri    = ins.get("priority", "LOW")
    pri_c  = {"HIGH": C["ink"],   "MEDIUM": C["muted"],
              "LOW":  C["muted"]}.get(pri, C["muted"])
    pri_bg = {"HIGH": C["faint"], "MEDIUM": C["faint"],
              "LOW":  "transparent"}.get(pri, "transparent")
    return html.Div([
        html.Div(style={
            "position": "absolute", "left": 0, "top": 0, "bottom": 0,
            "width": "4px", "background": bar_c,
            "borderRadius": "4px 0 0 4px",
        }),
        html.Div([
            html.Div([
                pill(tlabel, bar_c, bg),
                pill(pri, pri_c, pri_bg),
            ], style={"marginBottom": "10px"}),
            html.P(ins.get("title", ""), style={
                "fontFamily": SERIF, "fontSize": "15px", "fontWeight": "400",
                "color": C["ink"], "marginBottom": "6px", "lineHeight": "1.45",
            }),
            html.P(ins.get("body", ""), style={
                "fontFamily": SANS, "fontSize": "12px", "color": C["muted"],
                "lineHeight": "1.65", "margin": 0,
            }),
        ], style={"paddingLeft": "14px"}),
    ], style=card({
        "padding": "20px 20px 20px 22px",
        "position": "relative", "overflow": "hidden", "marginBottom": "12px",
    }))

def cluster_card(trend, gd):
    status = next((g["status"] for g in gd
                   if g["trend_name"] == trend["trend_name"]), "Stable")
    gpct   = next((g["growth_pct"] for g in gd
                   if g["trend_name"] == trend["trend_name"]), 0)
    kws    = trend.get("keywords", [])[:6]
    gstr   = f"+{gpct}%" if gpct > 0 else f"{gpct}%"
    gcol   = STATUS_C.get(status, C["slate"])
    accent = STATUS_BG.get(status, C["slate_lt"])
    return html.Div([
        html.Div(style={
            "background": accent, "borderRadius": "12px 12px 0 0",
            "padding": "10px 20px",
            "marginTop": "-24px", "marginLeft": "-24px",
            "marginRight": "-24px", "marginBottom": "16px",
            "display": "flex", "justifyContent": "space-between",
            "alignItems": "center",
        }, children=[
            html.Span(trend["trend_name"], style={
                "fontFamily": SERIF, "fontSize": "16px",
                "fontWeight": "400", "color": C["ink"],
            }),
            status_pill(status),
        ]),
        html.Div([
            html.Span(k, style={
                "fontFamily": SANS, "fontSize": "10px",
                "letterSpacing": "0.04em", "padding": "3px 10px",
                "borderRadius": "20px",
                "border": f"1px solid {C['border']}",
                "color": C["muted"], "marginRight": "5px",
                "marginBottom": "5px", "display": "inline-block",
                "background": C["faint"],
            }) for k in kws
        ], style={"marginBottom": "14px"}),
        html.Div(style=DIV),
        html.Div([
            html.Span(f"{trend['share_pct']}% media share", style={
                "fontFamily": SANS, "fontSize": "11px", "color": C["muted"],
            }),
            html.Span(gstr, style={
                "fontFamily": SANS, "fontSize": "13px",
                "fontWeight": "700", "color": gcol,
            }),
        ], style={"display": "flex", "justifyContent": "space-between",
                  "alignItems": "center"}),
    ], style=card({"marginBottom": "12px", "overflow": "hidden"}))

def outfit_card_comp(outfit):
    status  = outfit.get("status", "Stable")
    items   = outfit.get("items", [])
    palette = outfit.get("palette", [])
    pnames  = outfit.get("palette_names", [])
    accent  = STATUS_BG.get(status, C["slate_lt"])
    scol    = STATUS_C.get(status, C["slate"])
    return html.Div([
        html.Div(style={
            "background": accent, "borderRadius": "16px 16px 0 0",
            "padding": "12px 20px",
            "marginTop": "-24px", "marginLeft": "-24px",
            "marginRight": "-24px", "marginBottom": "18px",
            "display": "flex", "justifyContent": "space-between",
            "alignItems": "center",
        }, children=[
            html.Span(outfit.get("trend_name", "").upper(), style={
                "fontFamily": SANS, "fontSize": "10px", "fontWeight": "700",
                "letterSpacing": "0.12em", "color": scol,
            }),
            status_pill(status),
        ]),
        html.Div([
            html.Div([
                html.Div(style={
                    "width": "28px", "height": "28px",
                    "borderRadius": "50%", "background": col,
                    "marginBottom": "4px",
                    "border": f"2px solid {C['surface']}",
                    "boxShadow": f"0 0 0 1px {C['border']}",
                }),
                html.Span(pnames[i] if i < len(pnames) else "", style={
                    "fontFamily": SANS, "fontSize": "9px",
                    "color": C["muted"], "letterSpacing": "0.04em",
                }),
            ], style={"marginRight": "10px", "textAlign": "center"})
            for i, col in enumerate(palette)
        ], style={"display": "flex", "marginBottom": "16px"}),
        html.Div(style=DIV),
        html.Div([
            html.Div([
                html.Div(style={
                    "width": "6px", "height": "6px",
                    "borderRadius": "50%", "background": scol,
                    "marginTop": "5px", "marginRight": "10px",
                    "flexShrink": "0",
                }),
                html.Span(item, style={
                    "fontFamily": SANS, "fontSize": "12px",
                    "color": C["ink"], "lineHeight": "1.6",
                }),
            ], style={"display": "flex", "marginBottom": "5px"})
            for item in items
        ], style={"marginBottom": "16px"}),
        html.Div(style=DIV),
        html.P(outfit.get("occasion", ""), style={
            "fontFamily": SANS, "fontSize": "11px",
            "color": C["muted"], "marginBottom": "4px",
        }),
        html.P(f"Ref. — {', '.join(outfit.get('brands', []))}", style={
            "fontFamily": SANS, "fontSize": "11px",
            "color": C["muted"], "marginBottom": "8px",
        }),
        html.P(outfit.get("notes", ""), style={
            "fontFamily": SANS, "fontSize": "11px",
            "color": C["terra"], "fontStyle": "italic", "margin": 0,
        }),
    ], style=card({"overflow": "hidden", "marginBottom": "12px"}))

def rec_card_comp(rec):
    pri    = rec.get("priority", "LOW")
    pri_c  = {"HIGH": C["terra"], "MEDIUM": C["slate"],
              "LOW":  C["muted"]}.get(pri, C["muted"])
    pri_bg = {"HIGH": C["terra_lt"], "MEDIUM": C["slate_lt"],
              "LOW":  C["faint"]}.get(pri, C["faint"])
    return html.Div([
        html.Div([
            pill(pri, pri_c, pri_bg),
            html.Span(rec.get("horizon", ""), style={
                "fontFamily": SANS, "fontSize": "10px",
                "color": C["muted"], "letterSpacing": "0.04em",
            }),
        ], style={"display": "flex", "alignItems": "center",
                  "marginBottom": "10px"}),
        html.P(rec.get("action", ""), style={
            "fontFamily": SERIF, "fontSize": "15px", "fontWeight": "400",
            "color": C["ink"], "marginBottom": "6px", "lineHeight": "1.45",
        }),
        html.P(rec.get("rationale", ""), style={
            "fontFamily": SANS, "fontSize": "12px", "color": C["muted"],
            "lineHeight": "1.65", "margin": 0,
        }),
    ], style=card({
        "borderLeft": f"4px solid {pri_c}",
        "paddingLeft": "20px", "marginBottom": "12px",
    }))

def brand_card_comp(b):
    spread     = b.get("trend_spread", {})
    top_trends = sorted(spread.items(), key=lambda x: x[1], reverse=True)[:3]
    mom        = b.get("momentum", "Stable")
    mom_c  = {"Growing":  C["sage"], "Declining": C["rose"],
              "Stable":   C["slate"]}.get(mom, C["slate"])
    mom_bg = {"Growing":  C["sage_lt"], "Declining": C["rose_lt"],
              "Stable":   C["slate_lt"]}.get(mom, C["slate_lt"])
    return html.Div([
        html.Div([
            html.P(b.get("brand", ""), style={
                "fontFamily": SERIF, "fontSize": "18px",
                "fontWeight": "400", "color": C["ink"], "margin": 0,
            }),
            pill(mom, mom_c, mom_bg),
        ], style={"display": "flex", "justifyContent": "space-between",
                  "alignItems": "center", "marginBottom": "4px"}),
        html.P(b.get("positioning", ""), style={
            "fontFamily": SANS, "fontSize": "11px",
            "color": C["muted"], "marginBottom": "14px",
        }),
        html.Div(style=DIV),
        html.P(b.get("dominant_trend", ""), style={
            "fontFamily": SANS, "fontSize": "12px", "fontWeight": "600",
            "color": C["ink"], "marginBottom": "12px",
        }),
        html.Div([
            html.Div([
                html.Span(t, style={
                    "fontFamily": SANS, "fontSize": "10px",
                    "color": C["muted"], "display": "inline-block",
                    "width": "130px",
                }),
                html.Div(style={
                    "display": "inline-block", "height": "4px",
                    "width": f"{min(pct * 1.8, 160)}px",
                    "background": CHART_PAL[i % len(CHART_PAL)],
                    "borderRadius": "4px", "verticalAlign": "middle",
                    "marginLeft": "8px",
                }),
                html.Span(f" {pct}%", style={
                    "fontFamily": SANS, "fontSize": "10px",
                    "color": C["muted"], "marginLeft": "6px",
                }),
            ], style={"marginBottom": "7px"})
            for i, (t, pct) in enumerate(top_trends)
        ], style={"marginBottom": "12px"}),
        html.Div(style=DIV),
        html.P(
            f"{b.get('total_mentions', 0)} mentions  ·  "
            f"Period A: {b.get('period_a', 0)}   "
            f"Period B: {b.get('period_b', 0)}",
            style={"fontFamily": SANS, "fontSize": "10px",
                   "color": C["muted"], "letterSpacing": "0.04em",
                   "margin": 0},
        ),
    ], style=card({"marginBottom": "12px"}))

def metric_card_comp(label, value, sub, accent_color=None):
    ac = accent_color or C["terra"]
    return html.Div([
        html.Div(style={
            "height": "3px", "background": ac,
            "borderRadius": "3px", "marginBottom": "16px",
        }),
        html.P(label, style={
            "fontFamily": SANS, "fontSize": "10px", "fontWeight": "700",
            "letterSpacing": "0.1em", "textTransform": "uppercase",
            "color": C["muted"], "marginBottom": "8px",
        }),
        html.P(str(value), style={
            "fontFamily": SERIF, "fontSize": "30px",
            "fontWeight": "400", "color": C["ink"], "margin": "0 0 4px",
        }),
        html.P(str(sub), style={
            "fontFamily": SANS, "fontSize": "11px",
            "color": ac, "margin": 0,
        }),
    ], style=card({
        "borderRadius": "16px",
        "boxShadow": "0 2px 16px rgba(0,0,0,0.05)",
    }))

# ═══════════════════════════════════════════════════════════════════
#  STATS
# ═══════════════════════════════════════════════════════════════════

def get_stats(gd):
    if not gd: return 0, 0, "—", 0, 0
    n_em  = sum(1 for g in gd if g["status"] == "Emerging")
    n_dec = sum(1 for g in gd if g["status"] == "Declining")
    by_sh = sorted(gd, key=lambda x: x["share_pct"], reverse=True)
    dom   = by_sh[0]["trend_name"] if by_sh else "—"
    dom_s = by_sh[0]["share_pct"]  if by_sh else 0
    avg_g = round(
        sum(g["growth_pct"] for g in gd) / max(len(gd), 1), 1
    )
    return n_em, n_dec, dom, dom_s, avg_g

# ═══════════════════════════════════════════════════════════════════
#  APP INIT
# ═══════════════════════════════════════════════════════════════════

app = dash.Dash(
    __name__,
    external_stylesheets=[
        dbc.themes.BOOTSTRAP,
        "https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;500&display=swap",
    ],
    meta_tags=[{
        "name": "viewport",
        "content": "width=device-width, initial-scale=1, shrink-to-fit=no",
    }],
    title="Fashion Brand Intelligence",
    suppress_callback_exceptions=True,
)

NAV_TABS = [
    ("insights", "Key Insights"),
    ("overview", "Trend Overview"),
    ("growth",   "Trend Growth"),
    ("clusters", "Style Clusters"),
    ("brands",   "Brand Intelligence"),
    ("outfits",  "Outfit Recommendations"),
    ("strategy", "Strategic Actions"),
]

app.index_string = '''
<!DOCTYPE html>
<html>
<head>
{%metas%}
<title>{%title%}</title>
{%favicon%}
{%css%}
<style>
  * { box-sizing: border-box; }
  body { margin: 0; background: ''' + C["bg"] + '''; }
  .nav-btn { transition: background 0.15s, color 0.15s; }
  .nav-btn:hover {
    background: ''' + C["faint"] + ''' !important;
    color: ''' + C["ink"] + ''' !important;
  }
  .nav-scroll {
    display: flex; flex-wrap: nowrap;
    overflow-x: auto; -webkit-overflow-scrolling: touch;
    gap: 8px; padding-bottom: 4px; scrollbar-width: none;
  }
  .nav-scroll::-webkit-scrollbar { display: none; }
  .nav-scroll .nav-btn { flex-shrink: 0; }
  .masthead { padding: 28px 20px 20px; }
  .nav-bar  { padding: 12px 20px; }
  .content  { padding: 20px 16px; }
  @media (min-width: 768px) {
    .masthead { padding: 36px 48px 28px; }
    .nav-bar  { padding: 16px 48px; }
    .content  { padding: 36px 48px; }
  }
  .js-plotly-plot .plotly { overflow: hidden; }
</style>
</head>
<body>
{%app_entry%}
<footer>{%config%}{%scripts%}{%renderer%}</footer>
</body>
</html>
'''

app.layout = html.Div([
    # Masthead
    html.Div(className="masthead", children=[
        html.Div([
            html.Div(style={"width": "10px", "height": "10px",
                            "borderRadius": "50%", "background": C["terra"]}),
            html.Div(style={"width": "10px", "height": "10px",
                            "borderRadius": "50%", "background": C["sage"]}),
            html.Div(style={"width": "10px", "height": "10px",
                            "borderRadius": "50%", "background": C["slate"]}),
        ], style={"display": "flex", "gap": "12px", "marginBottom": "10px"}),
        html.H1("Fashion Brand Intelligence", style={
            "fontFamily": SERIF,
            "fontSize":   "clamp(22px, 5vw, 32px)",
            "fontWeight": "400",
            "color":      C["ink"],
            "margin":     "0 0 8px",
            "letterSpacing": "-0.01em",
        }),
        html.P(id="header-stats", style={
            "fontFamily":    SANS,
            "fontSize":      "11px",
            "color":         C["muted"],
            "letterSpacing": "0.06em",
            "margin":        0,
        }),
    ], style={
        "background":  C["surface"],
        "borderBottom": f"1px solid {C['border']}",
    }),

    # Nav
    html.Div(className="nav-bar", children=[
        html.Div(className="nav-scroll", children=[
            html.Button(
                label, id=f"nav-{key}", n_clicks=0,
                className="nav-btn",
                style={
                    "fontFamily":    SANS,
                    "fontSize":      "11px",
                    "fontWeight":    "600",
                    "letterSpacing": "0.05em",
                    "padding":       "8px 16px",
                    "border":        f"1px solid {C['border']}",
                    "borderRadius":  "20px",
                    "background":    "transparent",
                    "color":         C["muted"],
                    "cursor":        "pointer",
                    "whiteSpace":    "nowrap",
                }
            ) for key, label in NAV_TABS
        ]),
    ], style={
        "background":  C["surface"],
        "borderBottom": f"1px solid {C['border']}",
        "position":    "sticky",
        "top":         "0",
        "zIndex":      "100",
    }),

    html.Div(id="page-content", className="content",
             style={"maxWidth": "1280px", "margin": "0 auto"}),
    dcc.Store(id="active-tab", data="insights"),

], style={
    "fontFamily": SANS,
    "background": C["bg"],
    "minHeight":  "100vh",
})

# ═══════════════════════════════════════════════════════════════════
#  PAGE RENDERERS
# ═══════════════════════════════════════════════════════════════════

def render_insights():
    tr  = load_json("trends.json")
    gd  = load_json("trend_growth.json")
    bd  = load_json("brand_intelligence.json")
    ir  = load_json("insights.json")
    ins = ir.get("insights", []) if isinstance(ir, dict) else []
    n_em, n_dec, dom, dom_s, avg_g = get_stats(gd)
    return html.Div([
        dbc.Row([
            dbc.Col(metric_card_comp("Trends",   len(tr),
                                     f"{n_em} emerging",      C["terra"]), xs=6, md=3),
            dbc.Col(metric_card_comp("Emerging", n_em,
                                     f"avg +{avg_g}% growth", C["sage"]),  xs=6, md=3),
            dbc.Col(metric_card_comp("Brands",   len(bd),
                                     "mapped",                C["slate"]), xs=6, md=3),
            dbc.Col(metric_card_comp("Dominant", dom,
                                     f"{dom_s}% share",       C["plum"]),  xs=6, md=3),
        ], className="g-3", style={"marginBottom": "28px"}),
        sec("Auto-generated insights"),
        dbc.Row([
            dbc.Col(insight_card(i), xs=12, md=6)
            for i in ins
        ], className="g-3"),
    ])

def render_overview():
    tr = load_json("trends.json")
    gd = load_json("trend_growth.json")
    if not tr:
        return html.P("No trend data yet — pipeline is still running.",
                      style={"fontFamily": SANS, "color": C["muted"],
                             "padding": "20px"})
    df_share = pd.DataFrame(tr).sort_values("share_pct", ascending=True)
    colors   = [STATUS_C.get(
        next((g["status"] for g in gd
              if g["trend_name"] == t), "Stable"),
        C["slate"]) for t in df_share["trend_name"]]
    fig_bar = go.Figure(go.Bar(
        x=df_share["share_pct"], y=df_share["trend_name"],
        orientation="h",
        marker=dict(color=colors, line=dict(width=0)),
        text=[f"{v}%" for v in df_share["share_pct"]],
        textposition="outside",
        textfont=dict(size=11, color=C["ink"]),
        hovertemplate="<b>%{y}</b><br>Share: %{x}%<extra></extra>",
    ))
    fig_bar.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=SANS, size=11, color=C["muted"]),
        showlegend=False,
        height=380,
        margin=dict(l=0, r=64, t=8, b=8),
        xaxis=dict(showgrid=False, zeroline=False,
                   showticklabels=False, showline=False),
        yaxis=dict(showgrid=False, showline=False,
                   tickfont=dict(size=12, color=C["ink"])),
    )
    df_donut = pd.DataFrame(tr).sort_values(
        "share_pct", ascending=False).head(8)
    fig_donut = go.Figure(go.Pie(
        labels=df_donut["trend_name"],
        values=df_donut["share_pct"],
        hole=0.62,
        marker=dict(colors=CHART_PAL[:len(df_donut)],
                    line=dict(color=C["surface"], width=3)),
        textinfo="percent",
        textfont=dict(size=10, family=SANS),
        hovertemplate="<b>%{label}</b><br>%{percent}<extra></extra>",
    ))
    fig_donut.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=10, b=10),
        font=dict(family=SANS, size=11, color=C["muted"]),
        height=300, showlegend=True,
        legend=dict(orientation="v", x=1.02, y=0.5,
                    font=dict(size=10, color=C["ink"])),
    )
    return html.Div([
        sec("Media share distribution"),
        dbc.Row([
            dbc.Col([html.Div([
                dcc.Graph(figure=fig_bar,
                          config={"displayModeBar": False})
            ], style=card())], xs=12, md=7),
            dbc.Col([html.Div([
                dcc.Graph(figure=fig_donut,
                          config={"displayModeBar": False})
            ], style=card())], xs=12, md=5),
        ], className="g-3", style={"marginBottom": "28px"}),
        sec("All trends"),
        html.Div([
            html.Div([
                html.Div([
                    html.Span(t["trend_name"], style={
                        "fontFamily": SERIF,
                        "fontSize":   "14px",
                        "color":      C["ink"],
                    }),
                    status_pill(next(
                        (g["status"] for g in gd
                         if g["trend_name"] == t["trend_name"]),
                        "Stable"
                    )),
                ], style={"display": "flex", "alignItems": "center",
                          "gap": "10px", "flex": "1", "flexWrap": "wrap"}),
                html.Div(style={
                    "width":        f"{t['share_pct'] * 3}px",
                    "height":       "4px",
                    "background":   STATUS_C.get(
                        next((g["status"] for g in gd
                              if g["trend_name"] == t["trend_name"]),
                             "Stable"), C["slate"]),
                    "borderRadius": "4px",
                    "flex":         "2",
                    "margin":       "0 16px",
                    "minWidth":     "20px",
                }),
                html.Span(f"{t['share_pct']}%", style={
                    "fontFamily": SANS, "fontSize": "13px",
                    "fontWeight": "700", "color": C["ink"],
                    "minWidth": "38px", "textAlign": "right",
                }),
            ], style={
                "display":      "flex",
                "alignItems":   "center",
                "flexWrap":     "wrap",
                "gap":          "8px",
                "padding":      "14px 0",
                "borderBottom": f"1px solid {C['faint']}",
            })
            for t in sorted(tr, key=lambda x: x["share_pct"], reverse=True)
        ], style=card({"padding": "8px 20px"})),
    ])

def render_growth():
    gd = load_json("trend_growth.json")
    if not gd:
        return html.P("No growth data yet — pipeline is still running.",
                      style={"fontFamily": SANS, "color": C["muted"],
                             "padding": "20px"})
    df     = pd.DataFrame(gd).sort_values("growth_pct", ascending=True)
    colors = [STATUS_C.get(s, C["slate"]) for s in df["status"]]
    text   = [f"+{v}%" if v > 0 else f"{v}%" for v in df["growth_pct"]]

    fig_growth = go.Figure(go.Bar(
        x=df["growth_pct"], y=df["trend_name"],
        orientation="h",
        marker=dict(color=colors, line=dict(width=0)),
        text=text, textposition="outside",
        textfont=dict(size=11, color=C["ink"]),
        hovertemplate="<b>%{y}</b><br>Growth: %{x}%<extra></extra>",
    ))
    fig_growth.add_vline(x=0, line_width=1, line_color=C["border"])
    fig_growth.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=SANS, size=11, color=C["muted"]),
        showlegend=False,
        height=400,
        margin=dict(l=0, r=70, t=8, b=8),
        xaxis=dict(showgrid=False, zeroline=False,
                   showticklabels=False, showline=False),
        yaxis=dict(showgrid=False, showline=False,
                   tickfont=dict(size=12, color=C["ink"])),
    )

    fig_scatter = go.Figure(go.Scatter(
        x=df["share_pct"], y=df["growth_pct"],
        mode="markers+text",
        text=df["trend_name"],
        textposition="top center",
        textfont=dict(size=10, color=C["ink"], family=SANS),
        marker=dict(
            size=df["share_pct"].apply(lambda x: max(12, x * 2.4)),
            color=[STATUS_C.get(s, C["slate"]) for s in df["status"]],
            opacity=0.80,
            line=dict(width=2, color=C["surface"]),
        ),
        hovertemplate=(
            "<b>%{text}</b><br>"
            "Share: %{x}%<br>"
            "Growth: %{y}%<extra></extra>"
        ),
    ))
    fig_scatter.add_hline(y=0, line_width=1, line_dash="dot",
                          line_color=C["border"])
    fig_scatter.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=SANS, size=11, color=C["muted"]),
        showlegend=False,
        height=420,
        margin=dict(l=50, r=20, t=20, b=50),
        xaxis=dict(
            title="Media share (%)",
            showgrid=True, gridcolor=C["faint"],
            zeroline=False, showline=True, linecolor=C["border"],
            tickfont=dict(size=10),
        ),
        yaxis=dict(
            title="Period growth (%)",
            showgrid=True, gridcolor=C["faint"],
            zeroline=False, showline=True, linecolor=C["border"],
            tickfont=dict(size=10),
        ),
    )

    return html.Div([
        html.P(
            "Growth compares the normalised media share between the older "
            "half (Period A) and newer half (Period B) of the article corpus.",
            style={"fontFamily": SANS, "fontSize": "12px",
                   "color": C["muted"], "marginBottom": "24px",
                   "lineHeight": "1.7", "maxWidth": "580px"},
        ),
        sec("Growth by trend"),
        html.Div([
            dcc.Graph(figure=fig_growth, config={"displayModeBar": False})
        ], style=card({"marginBottom": "20px"})),
        sec("Share vs growth landscape"),
        html.Div([
            dcc.Graph(figure=fig_scatter, config={"displayModeBar": False})
        ], style=card({"marginBottom": "16px"})),
        html.Div([
            html.Div([
                html.Div(style={
                    "width": "10px", "height": "10px",
                    "borderRadius": "50%", "background": c,
                    "marginRight": "8px", "flexShrink": "0",
                }),
                html.Span(label, style={
                    "fontFamily": SANS, "fontSize": "11px",
                    "color": C["muted"],
                }),
            ], style={"display": "flex", "alignItems": "center",
                      "marginRight": "20px"})
            for label, c in [
                ("Emerging",  C["sage"]),
                ("Stable",    C["slate"]),
                ("Declining", C["rose"]),
            ]
        ], style={"display": "flex", "flexWrap": "wrap", "gap": "4px"}),
    ])

def render_clusters():
    tr = load_json("trends.json")
    gd = load_json("trend_growth.json")
    if not tr:
        return html.P("No cluster data yet — pipeline is still running.",
                      style={"fontFamily": SANS, "color": C["muted"],
                             "padding": "20px"})
    return html.Div([
        sec("Style clusters — labeled and interpreted"),
        dbc.Row([
            dbc.Col(cluster_card(t, gd), xs=12, md=6)
            for t in sorted(tr, key=lambda x: x["share_pct"], reverse=True)
        ], className="g-3"),
    ])

def render_brands():
    bd = load_json("brand_intelligence.json")
    if not bd:
        return html.P("No brand data yet — pipeline is still running.",
                      style={"fontFamily": SANS, "color": C["muted"],
                             "padding": "20px"})
    df  = pd.DataFrame(bd).head(14)
    fig = go.Figure(go.Bar(
        x=df["brand"], y=df["total_mentions"],
        marker=dict(color=CHART_PAL[:len(df)], line=dict(width=0)),
        text=df["total_mentions"], textposition="outside",
        textfont=dict(size=10, color=C["ink"]),
        hovertemplate="<b>%{x}</b><br>Mentions: %{y}<extra></extra>",
    ))
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family=SANS, size=11, color=C["muted"]),
        showlegend=False,
        height=300,
        margin=dict(l=0, r=0, t=10, b=50),
        xaxis=dict(showgrid=False, showline=False,
                   tickfont=dict(size=10, color=C["ink"]),
                   tickangle=-30),
        yaxis=dict(showgrid=True, gridcolor=C["faint"],
                   showticklabels=False, showline=False),
    )
    return html.Div([
        sec("Editorial mentions by brand"),
        html.Div([
            dcc.Graph(figure=fig, config={"displayModeBar": False})
        ], style=card({"marginBottom": "28px"})),
        sec("Brand profiles"),
        dbc.Row([
            dbc.Col(brand_card_comp(b), xs=12, md=6)
            for b in bd[:12]
        ], className="g-3"),
    ])

def render_outfits():
    o = load_json("outfits.json")
    if not o:
        return html.P("No outfit data yet — pipeline is still running.",
                      style={"fontFamily": SANS, "color": C["muted"],
                             "padding": "20px"})
    return html.Div([
        sec("Trend-derived outfit recommendations — emerging trends first"),
        dbc.Row([
            dbc.Col(outfit_card_comp(outfit), xs=12, md=6)
            for outfit in o
        ], className="g-3"),
    ])

def render_strategy():
    ir  = load_json("insights.json")
    rec = ir.get("recommendations", []) if isinstance(ir, dict) else []
    if not rec:
        return html.P("No strategy data yet — pipeline is still running.",
                      style={"fontFamily": SANS, "color": C["muted"],
                             "padding": "20px"})
    return html.Div([
        sec("Strategic recommendations"),
        html.P(
            "Actions are auto-generated from trend growth signals, "
            "brand gap analysis, and media share data.",
            style={"fontFamily": SANS, "fontSize": "12px",
                   "color": C["muted"], "marginBottom": "24px",
                   "lineHeight": "1.7", "maxWidth": "580px"},
        ),
        html.Div([rec_card_comp(r) for r in rec]),
    ])

PAGE_MAP = {
    "insights": render_insights,
    "overview": render_overview,
    "growth":   render_growth,
    "clusters": render_clusters,
    "brands":   render_brands,
    "outfits":  render_outfits,
    "strategy": render_strategy,
}

# ═══════════════════════════════════════════════════════════════════
#  CALLBACK
# ═══════════════════════════════════════════════════════════════════

@app.callback(
    Output("page-content",  "children"),
    Output("header-stats",  "children"),
    Output("active-tab",    "data"),
    [Input(f"nav-{key}", "n_clicks") for key in PAGE_MAP],
    prevent_initial_call=False,
)
def switch_page(*args):
    tr = load_json("trends.json")
    bd = load_json("brand_intelligence.json")
    ar = load_json("articles_with_trends.json")
    header = (
        f"{len(ar)} articles  ·  "
        f"{len(tr)} trends  ·  "
        f"{len(bd)} brands"
    )
    ctx = dash.callback_context
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return render_insights(), header, "insights"
    tab_key  = ctx.triggered[0]["prop_id"].split(".")[0].replace("nav-", "")
    renderer = PAGE_MAP.get(tab_key, render_insights)
    return renderer(), header, tab_key

# ═══════════════════════════════════════════════════════════════════
#  EXPOSE SERVER + RUN
# ═══════════════════════════════════════════════════════════════════

server = app.server

if __name__ == "__main__":
    import socket
    from pipeline.scheduler import start_scheduler

    start_scheduler()

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
    finally:
        s.close()

    print(f"\n  Fashion Brand Intelligence")
    print(f"  ─────────────────────────────────────")
    print(f"  This machine  →  http://localhost:{DASHBOARD_PORT}")
    print(f"  Other devices →  http://{local_ip}:{DASHBOARD_PORT}")
    print(f"  ─────────────────────────────────────\n")

    app.run(
        debug=False,
        port=DASHBOARD_PORT,
        host="0.0.0.0",
        dev_tools_hot_reload=False,
    )
