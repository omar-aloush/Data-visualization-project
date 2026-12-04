from pathlib import Path
import json

from dash import Dash, html, dcc, Input, Output, State, no_update
from flask import Response, send_file


STYLE = """
:root{--green:#153d31;--lime:#d4edba;--ink:#203c32;--muted:#738078;--line:#e0e7df;--canvas:#f4f7f2}
*{box-sizing:border-box}body{margin:0;font:16px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:var(--ink);background:var(--canvas)}a{color:inherit;text-decoration:none}button,input,select,textarea{font:inherit}button{cursor:pointer}button:focus-visible,a:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #99ba76;outline-offset:3px}
.sidebar{position:fixed;inset:0 auto 0 0;width:242px;background:var(--green);color:#c8d9cd;padding:35px 20px 24px;display:flex;flex-direction:column;z-index:10}.nav-item{display:flex;align-items:center;gap:10px;font-size:13px;white-space:nowrap;padding:16px 13px;border-radius:9px;margin-bottom:8px}.nav-item.active{background:var(--lime);color:var(--green);font-weight:650}.nav-icon{font-size:25px;line-height:20px}.lab-tag{border:1px solid #83a08a;border-radius:4px;font-size:8px;padding:3px 5px;margin-left:auto}
.workspace{margin-left:242px}.topbar{height:73px;background:#ffffffa0;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;padding:0 38px}.breadcrumb{font-size:12px;color:var(--muted)}.breadcrumb b{font-weight:500;color:var(--ink);margin-left:15px}.main{padding:32px 38px;max-width:1740px;margin:auto}.page-heading{display:flex;justify-content:space-between;align-items:center;gap:20px;margin-bottom:26px}.eyebrow{font-size:10px;font-weight:700;letter-spacing:2px;color:#498047}h1{font-size:34px;letter-spacing:-1.3px;font-weight:650;margin:10px 0}h2,h3,p{margin:0}.page-heading p{font-size:14px;color:var(--muted);line-height:1.6}.page-mark{font:52px Georgia,serif;color:#86a572}.button{padding:11px 16px;border:1px solid #cbdac6;border-radius:7px;background:white;color:var(--green);font-size:13px;font-weight:600;white-space:nowrap}.button.primary{background:var(--green);border-color:var(--green);color:white}.button:hover{filter:brightness(.96)}.reset-link{font-size:12px;color:#72866b;padding:8px}.filter-panel{background:white;border:1px solid var(--line);border-radius:12px;padding:16px;display:grid;grid-template-columns:.8fr .8fr 1fr 1fr 1fr 1.2fr;gap:13px}.filter-field>label{font-size:14px;color:var(--muted);display:block;margin-bottom:7px}.dash-dropdown{font-size:13px}.selection-line{display:flex;gap:15px;justify-content:space-between;align-items:center;font-size:12px;color:var(--muted);margin:14px 2px 23px}.notice:empty{display:none}.notice{padding:13px 16px;background:#edf4e5;border:1px solid #d5e4c8;border-radius:8px;margin-bottom:20px;font-size:13px;line-height:1.6}.notice.error{background:#fff0eb;color:#9b5142}.hero{position:relative;overflow:hidden;background:radial-gradient(ellipse at 60% 100%,#416b46,transparent 65%),#14382c;border-radius:16px;color:white;min-height:266px;display:grid;grid-template-columns:1.2fr .8fr .85fr;align-items:center;margin-bottom:25px}.hero-copy{padding:29px 32px;z-index:1}.hero-copy .eyebrow{color:#a9cb9a;font-size:9px}.hero-copy h2{font:40px/1.15 Georgia,serif;letter-spacing:-.7px;margin:14px 0}.hero-copy h2 em{color:var(--lime)}.hero-copy p{font-size:13px;line-height:1.7;color:#bed0c0;max-width:330px}.hero-pill{display:inline-block;border:1px solid #9bb28c70;border-radius:15px;font-size:10px;padding:5px 9px;color:#d6e9c6;margin-top:17px}.orbit-wrap{height:220px;display:grid;place-items:center;position:relative}.globe{width:154px;height:154px;background:radial-gradient(circle at 26% 22%,#bfd58c,#6b9258 35%,#1b4736 80%);border-radius:50%;box-shadow:inset -16px -12px 25px #0f332d;display:grid;place-items:center;transform:rotate(-20deg)}.globe span{font:94px Georgia,serif;color:#c9dfa839}.orbit{position:absolute;width:252px;height:160px;border:1px solid #c4dfa730;border-radius:50%;transform:rotate(-33deg)}.orbit.second{width:300px;height:196px;border-color:#c4dfa719}.orbit-spark{position:absolute;top:22px;right:3px;color:#d6eeb6;font-size:29px}.hero-total{padding:28px;z-index:1}.hero-total small{font-size:10px;letter-spacing:1.8px;color:#abc4a7}.hero-total strong{display:block;font-size:43px;font-weight:500;letter-spacing:-2px;margin:12px 0 4px;color:#dcefc5}.hero-total p{font-size:13px;color:#c6d5c5}.hero-total .detail{font-size:11px;color:#aec4aa;border-top:1px solid #ffffff22;padding-top:18px;margin-top:23px}.metric-control{display:flex;align-items:center;gap:12px;margin:21px 0}.metric-control>span{font-size:13px;color:var(--muted)}.metric-control .dash-dropdown{width:310px}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:20px}.kpi{background:white;border:1px solid var(--line);border-radius:11px;padding:20px 22px;min-height:128px}.kpi.accent{background:#e9f0df;border-color:#d7e2ca}.kpi-label{font-size:14px;color:#718068}.kpi strong{display:block;font-size:29px;line-height:1.3;font-weight:600;letter-spacing:-1px;margin:11px 0 6px}.kpi small{font-size:11px;line-height:1.5;color:var(--muted)}.evidence-strip{padding:13px 17px;background:#edf2e7;border:1px solid #dce6d3;border-radius:8px;color:#637456;font-size:13px;line-height:1.65;margin-bottom:22px}.evidence-strip strong{color:#365537}.chart-grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}.card{border:1px solid var(--line);border-radius:13px;background:white;overflow:hidden;min-width:0}.card.full{grid-column:1/-1}.card-header{display:flex;align-items:flex-start;justify-content:space-between;gap:18px;padding:22px 23px 5px}.card h3{font-size:16px;font-weight:600;letter-spacing:-.3px}.card-header p{font-size:12px;line-height:1.6;color:var(--muted);margin-top:6px}.card-header .eyebrow{font-size:8px;background:#f2f5ed;border-radius:4px;padding:5px 7px;white-space:nowrap}.chart-frame{display:block;width:100%;height:310px;border:0;background:transparent;padding:7px 12px}.chart-frame.tall{height:470px}.chart-frame.short{height:245px}.small-note{font-size:12px;line-height:1.7;color:var(--muted);padding:0 23px 16px}.table-wrap{overflow:auto;max-height:410px}table{width:100%;border-collapse:collapse;font-size:13px;text-align:left;white-space:nowrap}th{font-size:11px;color:#75836c;font-weight:500;padding:13px 22px;background:#f6f8f2;position:sticky;top:0}td{padding:13px 22px;border-top:1px solid #edf1e7;color:#5e6e5b}td:first-child{color:var(--ink);font-weight:500}.pill{display:inline-block;border-radius:5px;padding:4px 8px;background:#edf4e5;font-size:11px;color:#5a7e46}.pill.unknown{background:#f5f0e3;color:#9e7b40}.ledger-card{margin-top:21px}.ledger-card .card-header{padding-bottom:19px}summary{cursor:pointer;font-size:14px;font-weight:600;color:var(--green)}.field{display:flex;flex-direction:column;gap:8px;font-size:14px;color:var(--muted)}.field input,.field textarea{width:100%;border:1px solid #d9e3d2;border-radius:7px;padding:11px 12px;background:#fcfdf9;color:var(--ink);font-size:14px}.field textarea{resize:vertical}.lab-hero{padding:29px 31px;background:linear-gradient(105deg,#e8efde,#f7faf1);border:1px solid #d9e4ce;border-radius:14px;display:grid;grid-template-columns:1.2fr 1fr;align-items:center;gap:25px;margin-bottom:23px}.lab-hero h2{font:30px/1.3 Georgia,serif;margin:10px 0 12px;letter-spacing:-.5px}.lab-hero h2 em{color:#4e8248}.lab-hero p{font-size:13px;line-height:1.7;color:#76846e;max-width:450px}.score-formula{border-left:1px solid #cbdcbd;padding-left:27px}.score-formula small{font-size:9px;letter-spacing:1.6px;color:#788c69}.score-formula strong{display:block;font-size:27px;font-weight:500;color:#295c37;margin:13px 0 8px}.score-formula p{font-size:11px}.ranking{padding:7px 22px 17px;max-height:325px;overflow:auto}.rank-item{display:grid;grid-template-columns:25px 1fr auto;align-items:center;gap:12px;padding:12px 0;border-bottom:1px solid #edf1e8}.rank-position{font:19px Georgia,serif;color:#9bac91}.rank-item strong{font-size:13px;font-weight:600}.rank-item small{display:block;font-size:11px;color:var(--muted);margin-top:5px}.rank-score{background:#ebf3df;padding:7px 10px;color:#547e3e;border-radius:6px;font-size:19px}.rank-item:first-child .rank-score{background:var(--green);color:var(--lime)}.simulator{margin-top:24px}.sim-header{padding:27px 28px 22px;display:flex;justify-content:space-between;align-items:flex-start;border-bottom:1px solid var(--line)}.sim-header h2{font:31px/1.25 Georgia,serif;margin:10px 0 9px}.sim-header h2 em{color:#54864a}.sim-header p{font-size:13px;color:var(--muted);line-height:1.7}.sim-tag{border:1px solid #d7e3c9;background:#f5f8ee;padding:7px 10px;border-radius:5px;font-size:9px;letter-spacing:1px;color:#728361}.sim-body{display:grid;grid-template-columns:310px minmax(0,1fr)}.sim-controls{padding:24px;background:#fbfcf8;border-right:1px solid var(--line);display:flex;flex-direction:column;gap:24px}.sim-controls .field small{font-size:11px;line-height:1.65}.slider-caption{display:flex;justify-content:space-between;gap:12px;font-size:12px;color:#66735f;margin-bottom:12px}.slider-caption strong{color:#3b7442;font-weight:600}.sim-scope{padding-bottom:17px;border-bottom:1px solid var(--line);font-size:12px;line-height:1.7;color:var(--muted)}.sim-scope strong{display:block;color:var(--ink);font-size:14px;margin-bottom:6px}.sim-results{padding:25px;min-width:0}.sim-results h3{font-size:16px}.scenario-kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:17px}.scenario-kpi{padding:15px 12px;background:#f1f6e9;border-radius:8px}.scenario-kpi small{font-size:11px;color:var(--muted);line-height:1.6}.scenario-kpi strong{display:block;font-size:23px;font-weight:600;letter-spacing:-.7px;margin:9px 0}.scenario-insight{font-size:12px;line-height:1.8;color:#627553;background:#f3f7ed;border-radius:8px;padding:13px}.scenario-effects{font-size:12px;line-height:1.8;margin-top:17px;color:var(--muted)}.scenario-effects strong{color:var(--green)}.saved-row{padding:14px 23px;border-top:1px solid var(--line);font-size:13px}.saved-row small{display:block;color:var(--muted);font-size:11px;line-height:1.7;margin-top:6px}.empty-copy{padding:23px;font-size:13px;line-height:1.8;color:var(--muted)}.safety-note{font-size:11px;line-height:1.6;color:var(--muted)}.rc-slider-track{background-color:#43814b!important}.rc-slider-handle{border-color:#43814b!important}.rc-slider-dot-active{border-color:#43814b!important}
@media(min-width:1500px){.main{padding:38px 48px}.hero{min-height:282px}.hero-copy{padding:32px 37px}.hero-copy h2{font-size:44px}.hero-total strong{font-size:50px}.chart-frame{height:325px}}
@media(max-width:1180px){.sidebar{width:205px;padding-left:15px;padding-right:15px}.workspace{margin-left:205px}.main{padding:28px}.topbar{padding:0 28px}.filter-panel{grid-template-columns:repeat(3,1fr)}.hero{grid-template-columns:1.2fr .8fr}.orbit-wrap{position:absolute;right:180px;opacity:.35;pointer-events:none}.hero-total{z-index:1}.hero-copy h2{font-size:37px}.kpi{padding:18px}.kpi strong{font-size:26px}.sim-body{grid-template-columns:270px minmax(0,1fr)}.sim-results{padding:20px}.scenario-kpi strong{font-size:19px}.lab-hero{grid-template-columns:1fr}.score-formula{border-left:0;border-top:1px solid #cfddc1;padding:17px 0 0}}
@media(max-width:850px){.sidebar{width:175px;padding:24px 12px}.workspace{margin-left:175px}.nav-item{font-size:12px;padding:13px 10px;gap:8px}.nav-icon{font-size:21px}.lab-tag{font-size:7px}.main{padding:24px 20px}.topbar{padding:0 20px;height:64px}h1{font-size:30px}.page-heading p{font-size:13px}.hero-copy{padding:25px}.hero-copy h2{font-size:34px}.hero-copy p{font-size:12px;max-width:240px}.hero-total{padding:20px}.hero-total strong{font-size:34px}.orbit-wrap{right:110px}.kpis{grid-template-columns:1fr 1fr;gap:13px}.chart-grid{grid-template-columns:1fr}.chart-frame{height:300px}.chart-frame.tall{height:490px}.sim-body{grid-template-columns:1fr}.sim-controls{border-right:0;border-bottom:1px solid var(--line);display:grid;grid-template-columns:1fr 1fr;gap:25px}.sim-scope{grid-column:1/-1}.scenario-kpi strong{font-size:24px}.hero{min-height:280px}.sim-header{padding:24px;gap:20px}.sim-tag{font-size:8px}}
@media(max-width:580px){.sidebar{position:relative;width:100%;height:auto;display:block;padding:14px 16px}.sidebar nav{display:flex;gap:6px}.nav-item{font-size:10px;padding:10px 8px;margin:0;gap:5px}.nav-icon{font-size:17px}.lab-tag{display:none}.workspace{margin-left:0}.topbar{height:52px;padding:0 17px}.breadcrumb{font-size:10px}.breadcrumb b{margin-left:8px}.main{padding:24px 16px}.page-heading{margin-bottom:21px;align-items:flex-start}.page-mark{font-size:40px}h1{font-size:29px;margin-top:8px}.eyebrow{font-size:9px}.page-heading p{font-size:12px}.filter-panel{grid-template-columns:1fr 1fr;gap:12px;padding:14px}.filter-field>label{font-size:11px}.dash-dropdown{font-size:12px}.selection-line{align-items:flex-start;line-height:1.5;font-size:10px;margin-bottom:18px}.reset-link{font-size:10px;white-space:nowrap;padding:0}.hero{grid-template-columns:1fr;min-height:260px}.hero-copy{padding:25px}.hero-copy h2{font-size:39px}.hero-copy p{max-width:230px}.hero-total{display:none}.orbit-wrap{right:-90px;opacity:.5;width:260px}.kpi{min-height:120px;padding:17px 14px}.kpi-label{font-size:11px}.kpi strong{font-size:25px}.kpi small{font-size:10px}.metric-control{display:block}.metric-control>span{display:block;margin-bottom:8px;font-size:12px}.metric-control .dash-dropdown{width:100%}.evidence-strip{font-size:12px;padding:13px}.card-header{padding:20px 18px 5px}.card h3{font-size:15px}.card-header p{font-size:11px}.card-header .eyebrow{font-size:7px}.chart-frame{padding:5px 5px;height:300px}.chart-frame.tall{height:510px}td,th{padding-left:17px;padding-right:17px}.lab-hero{padding:24px}.lab-hero h2{font-size:28px}.lab-hero p{font-size:12px}.score-formula strong{font-size:25px}.sim-header{flex-direction:column;padding:24px 21px;gap:14px}.sim-header h2{font-size:30px}.sim-controls{display:flex;padding:22px;gap:24px}.sim-results{padding:20px 15px}.scenario-kpis{gap:7px}.scenario-kpi{padding:13px 9px}.scenario-kpi strong{font-size:18px}.scenario-kpi small{font-size:10px}.sim-controls .field input{font-size:16px}.field input,.field textarea{font-size:16px}}
"""


STYLE += """
.dash-dropdown{border-color:#d5e1cf!important;border-radius:7px!important;background:#fcfef9!important;color:#244431!important}
.dash-dropdown:hover,.dash-dropdown:focus{border-color:#85a975!important}
.dash-input-container{border-color:#d5e1cf!important}
.dash-slider-range{background:#3e7d46!important}.dash-slider-thumb{background:#3e7d46!important;border-color:#3e7d46!important}
"""


def fmt(value, digits=0):
    return "Unavailable" if value is None else f"{value:,.{digits}f}"


def options(values, label="All", key=None, name=None):
    return [{"label": label, "value": "all"}] + [
        {"label": row[name] if name else row, "value": str(row[key]) if key else row}
        for row in values
    ]


def field(label, component):
    return html.Label([html.Span(label), component], className="field")


def kpi(label, value, note, accent=False):
    return html.Div([html.Div(label, className="kpi-label"), html.Strong(value), html.Small(note)],
                    className="kpi accent" if accent else "kpi")


def chart(kind, data, *args, height="", title="Interactive amCharts visualization"):
    """Generate an amCharts frame. No .html file or Plotly chart is involved."""
    payload = json.dumps([data, *args], ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    call = f"VerdantCharts.{kind}('chart', ...{payload});"
    if kind == "tree":
        call += "const reset=document.createElement('button'); reset.textContent='Show all'; reset.style.cssText='position:absolute;right:10px;top:5px;z-index:2;background:white;border:1px solid #dce6d3;border-radius:5px;color:#38623e;padding:5px 9px;cursor:pointer;font-size:11px'; reset.onclick=()=>VerdantCharts.resetTree('chart'); document.body.append(reset);"
    document = """<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
    <style>
    html,body{height:100%;margin:0;font-family:system-ui,sans-serif}
    body{display:flex;flex-direction:column;overflow:hidden}
    #chart{flex:1;min-height:0;width:100%;position:relative}
    #chart-selection{display:flex;align-items:center;justify-content:space-between;gap:10px;
      margin:3px 8px 2px;padding:6px 8px;background:#f4f7f2;color:#365537;font-size:12px}
    #chart-selection[hidden],#chart-clear[hidden]{display:none}
    #chart-clear{font:inherit;color:#286447;background:white;border:1px solid #d5e1cf;
      border-radius:4px;padding:2px 6px;cursor:pointer}
    .chart-empty{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;box-sizing:border-box;padding:28px;background:radial-gradient(ellipse,#f2f6ec,transparent 70%);gap:13px;color:#284d36}
    .chart-empty strong{font-size:16px;font-weight:600}
    .chart-empty p{font-size:13px;line-height:1.8;color:#78836f;max-width:340px;margin:0}
    .empty-symbol{font-size:34px;color:#9bb88a}
    </style>
    <script src='/amcharts-lib/index.js'></script><script src='/amcharts-lib/xy.js'></script>
    <script src='/amcharts-lib/hierarchy.js'></script><script src='/amcharts-lib/Animated.js'></script>
    <script src='/amcharts-render.js'></script></head><body><div id='chart'></div>
    <div id='chart-selection' hidden><span id='chart-detail' role='status'></span><button id='chart-clear' type='button' hidden>Clear</button></div>
    <script>
    try {""" + call + """} catch(e) {document.getElementById('chart').textContent='Chart error: '+e.message; console.error(e);}
    </script></body></html>"""
    return html.Iframe(srcDoc=document, title=title, className=f"chart-frame {height}",
                       sandbox="allow-scripts allow-same-origin")


def card(title, subtitle, content, badge=None, full=False):
    return html.Section([
        html.Div([html.Div([html.H3(title), html.P(subtitle)]),
                  html.Span(badge, className="eyebrow") if badge else None], className="card-header"),
        content,
    ], className="card full" if full else "card")


def create_dashboard(server, engine):
    """Attach Dash to the existing Flask server and reuse its analytics functions."""
    here = Path(__file__).resolve().parent

    @server.get("/dashboard-style.css")
    def dashboard_style():
        return Response(STYLE, mimetype="text/css")

    @server.get("/amcharts-lib/<name>")
    def chart_library(name):
        if name not in {"index.js", "xy.js", "hierarchy.js", "Animated.js"}:
            return {"error": "Unknown chart asset"}, 404
        return send_file(here / ".amcharts" / name, mimetype="application/javascript", max_age=86400)

    @server.get("/amcharts-render.js")
    def chart_renderer():
        return send_file(here / "amcharts.js", mimetype="application/javascript", max_age=0)

    dash_app = Dash(__name__, server=server, url_base_pathname="/",
                    external_stylesheets=["/dashboard-style.css"],
                    suppress_callback_exceptions=True, title="VERDANT · Sustainability Intelligence",
                    update_title=None)
    server.extensions["verdant_dash"] = dash_app

    def layout():
        meta = engine["meta"]()
        month_options = [{"label": month, "value": month} for month in meta["months"]]
        def dropdown(id_, values, value="all"):
            return dcc.Dropdown(options=values, value=value, id=id_, clearable=False)
        return html.Div([
            dcc.Location(id="url", refresh=False),
            dcc.Store(id="current-filters"),
            html.Aside([
                html.Nav([
                    dcc.Link([html.Span("❧", className="nav-icon"), "Planet Impact"], href="/planet", id="nav-planet", className="nav-item active"),
                    dcc.Link([html.Span("✧", className="nav-icon"), "Opportunity Lab", html.Span("LAB", className="lab-tag")], href="/opportunity", id="nav-lab", className="nav-item"),
                ]),
            ], className="sidebar"),
            html.Div([
                html.Header(
                    html.Div(["Workspace /", html.B("Planet Impact", id="breadcrumb")], className="breadcrumb"),
                    className="topbar",
                ),
                html.Main([
                    html.Div([html.Div([html.Span("SUSTAINABILITY INTELLIGENCE", className="eyebrow"), html.H1("Planet Impact", id="page-title"), html.P("Explore what you sell. Understand what you can substantiate.", id="page-description")]), html.Span("❧", className="page-mark", id="page-mark")], className="page-heading"),
                    html.Div([
                        html.Div([html.Label("From", htmlFor="start"), dropdown("start", month_options, meta["months"][0])], className="filter-field"),
                        html.Div([html.Label("To", htmlFor="end"), dropdown("end", month_options, meta["months"][-1])], className="filter-field"),
                        html.Div([html.Label("Market", htmlFor="market"), dropdown("market", options(meta["markets"], "All markets", "code", "name"))], className="filter-field"),
                        html.Div([html.Label("Branch", htmlFor="branch"), dropdown("branch", options(meta["branches"], "All branches", "id", "name"))], className="filter-field"),
                        html.Div([html.Label("Category", htmlFor="category"), dropdown("category", options(meta["categories"], "All categories"))], className="filter-field"),
                        html.Div([html.Label("Product", htmlFor="product"), dropdown("product", options(meta["products"], "All products", "id", "name"))], className="filter-field"),
                    ], className="filter-panel"),
                    html.Div([
                        html.Span("Loading your sales records…", id="selection-summary"),
                        html.A("Reset selection", href="/planet", id="reset-link", className="reset-link"),
                    ], className="selection-line"),
                    html.Div([html.Span("Explore a metric"), dropdown("impact-metric", [{"label": v["label"], "value": k} for k, v in meta["metrics"].items()], "units")], id="metric-control", className="metric-control"),
                    dcc.Loading(html.Div(id="page-content"), type="circle", color="#54864a", delay_show=250),
                ], className="main"),
            ], className="workspace"),
        ])

    dash_app.layout = layout

    @dash_app.callback(Output("branch", "options"), Output("branch", "value"), Input("market", "value"), State("branch", "value"))
    def branches(market, current):
        rows = [b for b in engine["meta"]()["branches"] if market == "all" or b["market_code"] == market]
        return options(rows, "All branches", "id", "name"), current if current in ["all"] + [str(b["id"]) for b in rows] else "all"

    @dash_app.callback(Output("product", "options"), Output("product", "value"), Input("category", "value"), State("product", "value"))
    def products(category, current):
        rows = [p for p in engine["meta"]()["products"] if category == "all" or p["category"] == category]
        return options(rows, "All products", "id", "name"), current if current in ["all"] + [str(p["id"]) for p in rows] else "all"

    def impact_page(data):
        total, definition = data["totals"], data["definition"]
        unit, metric = definition["unit"], data["metric"]
        if metric == "units":
            country = sorted([dict(m, share=m["units"] / total["units"] * 100 if total["units"] else 0) for m in data["markets"]], key=lambda m: -m["units"])
            country_chart = chart("bars", country, "name", "share", "%", title="Share of recorded units by market")
            country_subtitle = "Share of selected recorded units (%)"
            message = "You are viewing recorded units. Choose an environmental metric to apply documented per-product factors."
        else:
            country_chart = chart("bars", data["markets"], "name", "per_1000_units", f" {unit} per 1,000 units", title="Impact per 1,000 sold units by market")
            country_subtitle = f"{unit} per 1,000 recorded units · compare alongside coverage"
            message = f"Factors cover {total['coverage']:.1f}% of selected units. Estimates include only products with a factor; missing factors remain unavailable."
        table_rows = [html.Tr([html.Td(p["name"]), html.Td(p["category"]), html.Td(fmt(p["units"])),
                              html.Td(fmt(p["value"], 1) if p["value"] is not None else "Unavailable"),
                              html.Td(html.Span(f"{p['coverage']:.0f}%" if p["value"] is not None else "No factor", className="pill" if p["value"] is not None else "pill unknown"))])
                      for p in sorted(data["products"], key=lambda p: -p["units"])]
        return html.Div([
            html.Section([
                html.Div([html.Span("FROM COMMERCE TO CONSEQUENCE", className="eyebrow"), html.H2(["Every number", html.Br(), "has a ", html.Em("story.")]), html.P("Explore sales by market and product, and see which environmental estimates have supporting data."), html.Span("Recorded sales · Documented assumptions", className="hero-pill")], className="hero-copy"),
                html.Div([html.Div(className="orbit"), html.Div(className="orbit second"), html.Div(html.Span("V"), className="globe"), html.Span("✦", className="orbit-spark")], className="orbit-wrap", **{"aria-hidden": "true"}),
                html.Div([html.Small("SELECTED PORTFOLIO"), html.Strong(fmt(total["units"])), html.P("recorded units sold"), html.Div(f"{len(data['products'])} products · {len(data['markets'])} markets", className="detail")], className="hero-total"),
            ], className="hero"),
            html.Div([
                kpi(definition["label"], fmt(total["value"], 0 if metric == "units" else 1), unit + " · " + definition["kind"], True),
                kpi("Evidence coverage", f"{total['coverage']:.1f}%", "Share of sold units with a known factor" if metric != "units" else "Units come directly from your sales data"),
                kpi("Portfolio products", str(len(data["products"])), f"Across {len(data['categories'])} product categories"),
                kpi("Recorded revenue", fmt(total["revenue"]), "Original source amounts · currency unspecified"),
            ], className="kpis"),
            html.Div([html.Strong("A clear distinction. "), message], className="evidence-strip"),
            html.Div([
                card("A footprint over time", f"Monthly {definition['label'].lower()} · {unit}", chart("line", data["monthly"], "value", title="Monthly contribution trend"), "MONTHLY"),
                card("Where it adds up", f"Category contributions by region · {unit}", chart("stacked", data["categories"], data["regions"], title="Category contributions stacked by region")),
                card("Markets in perspective", country_subtitle, country_chart, "COMPARABLE VIEW"),
                card("The product ecosystem", f"Click a category to explore product contributions · {unit}", chart("tree", data["hierarchy"], title="Interactive category and product treemap")),
                card("Business meets impact", f"Product revenue × {definition['label'].lower()} ({unit})", chart("scatter", data["products"], {"x": "revenue", "y": "value", "tooltip": "{name}\nRevenue: {valueX.formatNumber('#,###.##')}\nContribution: {valueY.formatNumber('#,###.##')}"}, title="Reported product revenue versus contribution"), full=True),
            ], className="chart-grid"),
            html.Section([html.Div([html.Div([html.Span("TRACEABLE TO THE PRODUCT", className="eyebrow"), html.H3("Your evidence ledger"), html.P("Contribution and factor coverage for the current selection")])], className="card-header"), html.Div(html.Table([html.Thead(html.Tr([html.Th(t) for t in ["Product", "Category", "Recorded units", f"Contribution ({unit})", "Coverage"]])), html.Tbody(table_rows)]), className="table-wrap")], className="card ledger-card"),
        ])

    def opportunity_page(data):
        eligible = [m for m in data["markets"] if m["score"] is not None]
        leading = eligible[0] if eligible else None
        rank_items = [html.Div([html.Span(str(i + 1).zfill(2), className="rank-position"), html.Div([html.Strong(m["name"]), html.Small(f"Unit growth {m['growth']:+.1f}% · margin {m['margin']:.1f}%" if m["growth"] is not None else "Six-month comparison unavailable")]), html.Span(fmt(m["score"], 1) if m["score"] is not None else "—", className="rank-score")], className="rank-item") for i, m in enumerate(data["markets"])]
        controls = html.Div([
            html.Div([html.Strong("Baseline: your current selection"), "The entire selected date range is modeled. Choose a market, branch or product using the filters above."], className="sim-scope"),
            field("Incremental marketing spend", dcc.Input(id="scenario-budget", type="number", min=0, max=1e9, value=0, debounce=True)),
            html.Div([html.Div(["Expected demand change", html.Strong("0%", id="demand-value")], className="slider-caption"), dcc.Slider(id="scenario-demand", min=-50, max=100, step=1, value=0, marks={-50: "−50%", 0: "0%", 50: "+50%", 100: "+100%"}, updatemode="mouseup")]),
            html.Div([html.Div(["Assumed sales uplift", html.Strong("0%", id="conversion-value")], className="slider-caption"), dcc.Slider(id="scenario-conversion", min=0, max=50, step=1, value=0, marks={0: "0%", 25: "+25%", 50: "+50%"}, updatemode="mouseup"), html.Small("Assumed conversion-driven sales multiplier. Actual conversion data is unavailable.", className="safety-note")]),
            field("Total available inventory", dcc.Input(id="scenario-inventory", type="number", min=0, max=1e9, step=1, placeholder="Blank = no stock cap", debounce=True)),
            html.Small("Stock caps total projected units, including the baseline. Budget is a cost; it does not create automatic sales uplift.", className="safety-note"),
            html.Button("Reset scenario", id="reset-scenario", n_clicks=0, className="button"),
        ], className="sim-controls")
        return html.Div([
            html.Section([html.Div([html.Span("SIGNALS, WITH THEIR REASONING ATTACHED", className="eyebrow"), html.H2(["Potential is a starting point.", html.Br(), html.Em("Make your next move measurable.")]), html.P("Compare unit-sales momentum, reported margin, and room to expand your portfolio footprint.")]), html.Div([html.Small("OPPORTUNITY SCORE"), html.Strong("45% + 35% + 20%"), html.P("Unit growth · Profit margin · Footprint gap"), html.P("Normalized components. Transparent weights.")], className="score-formula")], className="lab-hero"),
            html.Div([kpi("Highest relative score", fmt(leading["score"], 1) if leading else "—", leading["name"] if leading else "Select at least six calendar months", True), kpi("Markets in view", str(len(data["markets"])), f"{len(eligible)} with a complete growth comparison"), kpi("Recorded units", fmt(data["totals"]["units"]), "Actual sold units in your selection"), kpi("Reported margin", f"{data['totals']['profit'] / data['totals']['revenue'] * 100:.1f}%" if data["totals"]["revenue"] else "—", "Recorded profit divided by recorded revenue")], className="kpis"),
            html.Div("Traffic and verified green adoption were not supplied. The landscape uses unit-sales growth and reported margin. A high relative score can still represent a declining market.", className="evidence-strip"),
            html.Div([
                card("The opportunity landscape", "X: reported profit margin (%) · Y: recent unit growth (%) · bubble size: units", chart("scatter", data["markets"], {"x": "margin", "y": "growth", "market": True, "quadrant": True, "tooltip": "{name}\nMargin: {valueX.formatNumber('#.0')}%\nUnit growth: {valueY.formatNumber('#.0')}%\nOpportunity score: {score}", "emptyTitle": "Choose a six-month window", "emptyDetail": "The comparison needs three recent months and the preceding three months, with a positive prior baseline."}, title="Market opportunity scatter plot")),
                card("Markets to investigate", "Latest three months versus the preceding three · relative scores", html.Div(rank_items or html.P("No markets in this selection."), className="ranking")),
                card("Demand, branch by branch", "Recorded units · darker cells indicate stronger category sales", chart("heatmap", data["heatmap"], height="tall", title="Branch by category sales heatmap"), "BRANCH × CATEGORY", full=True),
            ], className="chart-grid"),
            html.Section([
                html.Div([html.Div([html.Span("WHAT IF?", className="eyebrow"), html.H2(["A small experiment.", html.Br(), html.Em("A clearer decision.")]), html.P("Change the assumptions. See the modeled outcome immediately.")]), html.Span("SCENARIO · NOT A FORECAST", className="sim-tag")], className="sim-header"),
                html.Div([controls, dcc.Loading(html.Div(id="scenario-output", className="sim-results"), color="#54864a", delay_show=200)], className="sim-body"),
            ], className="card simulator"),
            html.Div(style={"height":"22px"}),
            card("Your research notebook", "Previously saved scenario results", html.Div(saved_items()), full=True),
        ])

    @dash_app.callback(
        Output("page-content", "children"), Output("page-title", "children"),
        Output("page-description", "children"), Output("page-mark", "children"),
        Output("breadcrumb", "children"), Output("nav-planet", "className"), Output("nav-lab", "className"),
        Output("current-filters", "data"), Output("selection-summary", "children"),
        Output("reset-link", "href"), Output("metric-control", "style"),
        Input("url", "pathname"), Input("start", "value"), Input("end", "value"),
        Input("market", "value"), Input("branch", "value"), Input("category", "value"),
        Input("product", "value"), Input("impact-metric", "value"))
    def update_page(path, start, end, market, branch, category, product, metric):
        is_lab = path == "/opportunity"
        title = "Opportunity Lab" if is_lab else "Planet Impact"
        raw = dict(start=start, end=end, market=market or "all", branch=branch or "all", cats=[] if category in (None, "all") else [category], product=product or "all")
        try:
            filters = engine["filters"](raw)
            data = engine["opportunity"](filters) if is_lab else engine["impact"](filters, metric or "units")
            content = opportunity_page(data) if is_lab else impact_page(data)
            summary = f"{start} — {end} · {data['records']:,} monthly sales records"
        except ValueError as error:
            content = html.Div(str(error), className="notice error")
            filters = no_update
            summary = "Adjust your filters to see the available data."
        return (content, title,
            "Turn market signals into assumptions you can test." if is_lab else "Explore what you sell. Understand what you can substantiate.",
            "✧" if is_lab else "❧", title, "nav-item" if is_lab else "nav-item active",
            "nav-item active" if is_lab else "nav-item", filters, summary,
            "/opportunity" if is_lab else "/planet",
            {"display": "none"} if is_lab else {})

    @dash_app.callback(Output("scenario-output", "children"),
        Output("demand-value", "children"), Output("conversion-value", "children"),
        Input("current-filters", "data"), Input("scenario-budget", "value"), Input("scenario-demand", "value"),
        Input("scenario-conversion", "value"), Input("scenario-inventory", "value"))
    def calculate(filters, budget, demand, conversion, inventory):
        if not filters:
            return html.P("Select sales data to begin."), "0%", "0%"
        payload = dict(filters=filters, budget=budget or 0, demand_change=demand or 0, conversion_uplift=conversion or 0, inventory=inventory)
        try:
            result = engine["simulate"](payload)
        except ValueError as error:
            return html.Div(str(error), className="notice error"), f"{demand or 0:+g}%", f"{conversion or 0:+g}%"
        current, projected = result["current"], result["projected"]
        cards = [html.Div([html.Small(label), html.Strong(fmt(projected[key], 0)), html.Small(f"Current: {fmt(current[key])}")], className="scenario-kpi")
                 for key, label in [("revenue", "Projected revenue"), ("profit", "Projected profit"), ("units", "Projected units")]]
        break_even = fmt(result["break_even_additional_units"], 1) if result["break_even_additional_units"] is not None else "Unavailable with nonpositive unit profit"
        message = f"Additional units: {result['additional_units']:+,.1f}. Incremental profit after marketing: {result['incremental_profit']:+,.2f}. Break-even additional units: {break_even}."
        if result["inventory_limited"]:
            message += f" Stock constrains this scenario; unmet modeled demand is {result['unmet_demand']:,.1f} units."
        effects = [html.Div([html.Strong(item["label"] + ": "),
            f"{fmt(item['current'], 1)} → {fmt(item['projected'], 1)} {item['unit']} · coverage {item['coverage']:.1f}%"])
            for item in result["impacts"] if item["current"] is not None]
        if not effects:
            effects = [html.P("Environmental effects are unavailable for this selection because it has no documented product factors.")]
        children = [html.H3("The modeled outcome"), html.Div(cards, className="scenario-kpis"),
                    chart("comparison", result, height="short", title="Current versus projected revenue and profit"),
                    html.Div(message, className="scenario-insight"), html.Div(effects, className="scenario-effects")]
        return children, f"{demand or 0:+g}%", f"{conversion or 0:+g}%"

    @dash_app.callback(Output("scenario-budget", "value"), Output("scenario-demand", "value"),
        Output("scenario-conversion", "value"), Output("scenario-inventory", "value"),
        Input("reset-scenario", "n_clicks"), prevent_initial_call=True)
    def reset_scenario(clicks):
        return (0, 0, 0, None) if clicks else (no_update,) * 4

    def saved_items():
        with server.test_client() as client:
            rows = client.get("/api/scenarios").get_json()
        return [html.Div([html.Strong(row["name"]), html.Small(
            f"Saved {row['created_at']} UTC · Demand {row['inputs']['demand_change']:+g}% · "
            f"Sales uplift {row['inputs']['conversion_uplift']:+g}% · Spend {fmt(row['inputs']['budget'])} · "
            f"Projected profit {fmt(row['result']['projected']['profit'], 2)}")], className="saved-row")
            for row in rows] or html.P("No saved scenarios.", className="empty-copy")

    return dash_app
