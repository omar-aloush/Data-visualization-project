
from pathlib import Path
import json
import math
import sqlite3

from flask import Flask, current_app, jsonify, request


DATABASE_PATH = Path(__file__).resolve().parent / "data" / "verdant.db"
PORT = 5001


METRICS = {
    "units": {"label": "Units sold", "unit": "units", "kind": "Recorded sales"},
    "plastic_items": {"label": "Plastic items displaced", "unit": "items", "kind": "Modeled estimate"},
    "packaging_kg": {"label": "Packaging reduction", "unit": "kg", "kind": "Modeled estimate"},
    "recycled_kg": {"label": "Recycled material associated", "unit": "kg", "kind": "Modeled estimate"},
    "reusable_units": {"label": "Reusable product sales", "unit": "units", "kind": "User-classified sales"},
    "co2_kg": {"label": "CO₂e savings", "unit": "kg CO₂e", "kind": "Modeled estimate"},
}


class InputError(ValueError):
    pass


def source_query(sql, params=()):
    path = Path(current_app.config["VERDANT_DATABASE"])
    con = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        con.row_factory = sqlite3.Row
        return [dict(row) for row in con.execute(sql, params)]
    finally:
        con.close()


def write_connection():
    con = sqlite3.connect(current_app.config["VERDANT_DATABASE"], timeout=10)
    con.row_factory = sqlite3.Row
    return con


def metadata():
    return {
        "months": [r["month"] for r in source_query("SELECT DISTINCT month FROM sales ORDER BY month")],
        "markets": source_query("SELECT DISTINCT market_code AS code, market AS name, region FROM branches ORDER BY market"),
        "branches": source_query("SELECT id, name, market, market_code FROM branches ORDER BY name"),
        "products": source_query("SELECT id, name, category FROM products ORDER BY name"),
        "categories": [r["category"] for r in source_query("SELECT DISTINCT category FROM products ORDER BY category")],
        "metrics": METRICS,
        "currency_note": "Currency is unspecified in the workbook. Amounts retain their original values; cross-country totals assume comparability and are not FX-adjusted.",
    }


def parse_filters(raw):
    meta = metadata()
    months = meta["months"]
    if not months:
        raise InputError("The sales database contains no months.")
    start, end = raw.get("start") or months[0], raw.get("end") or months[-1]
    if start not in months or end not in months or start > end:
        raise InputError("Choose an available start and end month, with start before end.")
    market = str(raw.get("market") or "all")
    branch = str(raw.get("branch") or "all")
    product = str(raw.get("product") or "all")
    cats = raw.get("cats") or raw.get("category") or ""
    if isinstance(cats, str):
        cats = [c for c in cats.split(",") if c and c != "all"]
    if not isinstance(cats, list) or any(c not in meta["categories"] for c in cats):
        raise InputError("Unknown product category.")
    if market not in ["all"] + [m["code"] for m in meta["markets"]]:
        raise InputError("Unknown market.")
    selected_branch = next((b for b in meta["branches"] if str(b["id"]) == branch), None)
    if branch != "all" and selected_branch is None:
        raise InputError("Unknown branch.")
    if selected_branch and market != "all" and selected_branch["market_code"] != market:
        raise InputError("The selected branch does not belong to this market.")
    selected_product = next((p for p in meta["products"] if str(p["id"]) == product), None)
    if product != "all" and selected_product is None:
        raise InputError("Unknown product.")
    if selected_product and cats and selected_product["category"] not in cats:
        raise InputError("The selected product does not belong to this category.")
    return dict(start=start, end=end, market=market, branch=branch, product=product, cats=cats)


def sales_rows(filters):
    clauses = ["s.month BETWEEN ? AND ?"]
    params = [filters["start"], filters["end"]]
    for key, field in [("market", "b.market_code"), ("branch", "s.branch_id"), ("product", "s.product_id")]:
        if filters[key] != "all":
            clauses.append(f"{field} = ?")
            params.append(filters[key])
    if filters["cats"]:
        clauses.append("p.category IN (" + ",".join("?" for _ in filters["cats"]) + ")")
        params.extend(filters["cats"])
    # The teammate's original schema has cost; the supplied workbook DB also has profit.
    columns = {r["name"] for r in source_query("PRAGMA table_info(sales)")}
    profit = "s.profit" if "profit" in columns else "s.revenue - s.cost"
    return source_query(f"""
        SELECT s.month, s.product_id, s.branch_id, p.name AS product, p.category,
               b.name AS branch, b.market, b.market_code, b.region,
               SUM(s.units) AS units, SUM(s.orders) AS orders,
               SUM(s.revenue) AS revenue, SUM({profit}) AS profit
        FROM sales s
        JOIN products p ON p.id = s.product_id
        JOIN branches b ON b.id = s.branch_id
        WHERE {' AND '.join(clauses)}
        GROUP BY s.month, s.product_id, s.branch_id
        ORDER BY s.month, b.market, b.name, p.name
    """, params)


def factors():
    con = write_connection()
    try:
        return [dict(r) for r in con.execute("SELECT * FROM verdant_impact_factors ORDER BY product_id, metric")]
    finally:
        con.close()


def metric_value(row, metric, lookup):
    if metric == "units":
        return row["units"]
    factor = lookup.get((row["product_id"], metric))
    return None if factor is None else row["units"] * factor["value"]


def sum_group(rows, metric, lookup):
    known = [(r, metric_value(r, metric, lookup)) for r in rows]
    covered = sum(r["units"] for r, v in known if v is not None)
    units = sum(r["units"] for r in rows)
    values = [v for _, v in known if v is not None]
    return {
        "value": sum(values) if values else None,
        "units": units,
        "covered_units": covered,
        "coverage": covered / units * 100 if units else 0,
        "revenue": sum(r["revenue"] for r in rows),
        "profit": sum(r["profit"] for r in rows),
    }


def grouped(rows, key):
    groups = {}
    for row in rows:
        group_name = row[key]
        if group_name not in groups:
            groups[group_name] = []
        groups[group_name].append(row)
    return groups


def planet(filters, metric):
    if not isinstance(metric, str) or metric not in METRICS:
        raise InputError("Unknown impact metric.")
    rows = sales_rows(filters)
    lookup = {(f["product_id"], f["metric"]): f for f in factors()}
    summarize = lambda group: sum_group(group, metric, lookup)
    totals = summarize(rows)
    monthly = [dict(month=k, **summarize(v)) for k, v in sorted(grouped(rows, "month").items())]
    regions = sorted({r["region"] for r in rows})
    categories = []
    for category, group in grouped(rows, "category").items():
        item = dict(category=category, **summarize(group))
        for index, region in enumerate(regions):
            item[f"region_{index}"] = summarize([r for r in group if r["region"] == region])["value"]
        categories.append(item)
    categories.sort(key=lambda r: -(r["value"] or 0))
    markets = []
    for market, group in grouped(rows, "market").items():
        item = dict(name=market, code=group[0]["market_code"], **summarize(group))
        item["per_1000_units"] = item["value"] / item["units"] * 1000 if item["value"] is not None and item["units"] else None
        markets.append(item)
    markets.sort(key=lambda r: -(r["per_1000_units"] or 0))
    products = [dict(id=k, name=v[0]["product"], category=v[0]["category"], **summarize(v))
                for k, v in grouped(rows, "product_id").items()]
    hierarchy = {"name": "Portfolio", "children": []}
    for category in categories:
        children = [dict(name=p["name"], value=p["value"], product_id=p["id"])
                    for p in products if p["category"] == category["category"] and (p["value"] or 0) > 0]
        if children:
            hierarchy["children"].append(dict(name=category["category"], children=children))
    return dict(filters=filters, metric=metric, definition=METRICS[metric], totals=totals,
                monthly=monthly, categories=categories, markets=markets, regions=regions,
                products=products, hierarchy=hierarchy, records=len(rows),
                available_metrics={key: sum_group(rows, key, lookup) for key in METRICS})


def shift_month(month, count):
    y, m = map(int, month.split("-"))
    n = y * 12 + m - 1 + count
    return f"{n // 12:04d}-{n % 12 + 1:02d}"


def opportunity(filters):
    rows = sales_rows(filters)
    periods = [shift_month(filters["end"], i) for i in range(-5, 1)]
    recent, previous = periods[3:], periods[:3]
    available = {r["month"] for r in rows}
    compare = filters["start"] <= periods[0] and set(periods).issubset(available)
    all_units = sum(r["units"] for r in rows)
    markets = []
    for name, group in grouped(rows, "market").items():
        units = sum(r["units"] for r in group)
        revenue = sum(r["revenue"] for r in group)
        profit = sum(r["profit"] for r in group)
        old = sum(r["units"] for r in group if r["month"] in previous)
        new = sum(r["units"] for r in group if r["month"] in recent)
        complete = set(periods).issubset({r["month"] for r in group})
        growth = (new / old - 1) * 100 if compare and complete and old > 0 else None
        markets.append(dict(name=name, code=group[0]["market_code"], units=units, revenue=revenue,
                            profit=profit, margin=profit / revenue * 100 if revenue else 0,
                            growth=growth, previous_units=old, recent_units=new,
                            footprint_gap=100 - units / all_units * 100 if all_units else 0,
                            score=None, components={}))
    eligible = [m for m in markets if m["growth"] is not None]
    weights = {"growth": .45, "margin": .35, "footprint_gap": .20}
    for key, weight in weights.items():
        vals = [m[key] for m in eligible]
        if not vals:
            continue
        low, high = min(vals), max(vals)
        for market in eligible:
            normalized = (market[key] - low) / (high - low) * 100 if high > low else 50
            market["components"][key] = dict(raw=market[key], normalized=normalized, weight=weight)
    for market in eligible:
        market["score"] = round(sum(v["normalized"] * v["weight"] for v in market["components"].values()), 1)
    markets.sort(key=lambda m: (m["score"] is not None, m["score"] or 0), reverse=True)
    heatmap = []
    for branch_id, group in grouped(rows, "branch_id").items():
        for category, values in grouped(group, "category").items():
            heatmap.append(dict(branch=group[0]["branch"], category=category,
                                branch_id=branch_id, units=sum(r["units"] for r in values)))
    alerts = []
    for m in markets:
        if m["growth"] is not None and m["growth"] < -5:
            alerts.append(dict(kind="watch", title=f"Unit sales fell in {m['name']}",
                detail=f"Latest three-month units are down {abs(m['growth']):.1f}% versus the previous three months.", code=m["code"]))
        if m["profit"] < 0:
            alerts.append(dict(kind="watch", title=f"Negative reported profit in {m['name']}",
                detail="Review the product mix and recorded profitability before increasing spend.", code=m["code"]))
    if eligible:
        best = max(eligible, key=lambda m: m["growth"])
        if best["growth"] > 0:
            alerts.append(dict(kind="growth", title=f"Momentum in {best['name']}",
                detail=f"Latest three-month units grew {best['growth']:.1f}%. Test an explicitly assumed uplift in the simulator.", code=best["code"]))
    if markets:
        top_units = max(markets, key=lambda m: m["units"])
        if all_units and top_units["units"] / all_units > .4:
            alerts.append(dict(kind="watch", title="Sales concentration", detail=f"{top_units['name']} represents {top_units['units'] / all_units * 100:.1f}% of selected units.", code=top_units["code"]))
    if not alerts:
        alerts.append(dict(kind="neutral", title="No threshold alerts in this selection", detail="Rules check demand declines beyond 5%, negative reported profit, positive growth, and unit concentration above 40%.", code=None))
    return dict(filters=filters, markets=markets, heatmap=heatmap, alerts=alerts,
                periods=dict(recent=recent, previous=previous, available=compare),
                weights=weights, totals=dict(units=all_units, revenue=sum(r["revenue"] for r in rows),
                    profit=sum(r["profit"] for r in rows)), records=len(rows))


def number(raw, name, default, low, high, nullable=False):
    value = raw.get(name, default)
    if nullable and (value is None or value == ""):
        return None
    if isinstance(value, bool):
        raise InputError(f"{name} must be a number.")
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise InputError(f"{name} must be a number.")
    if not math.isfinite(value) or not low <= value <= high:
        raise InputError(f"{name} must be between {low:g} and {high:g}.")
    return value


def simulate(payload):
    if not isinstance(payload, dict) or not isinstance(payload.get("filters", {}), dict):
        raise InputError("Send an object containing filters and scenario inputs.")
    filters = parse_filters(payload.get("filters", {}))
    rows = sales_rows(filters)
    units = sum(r["units"] for r in rows)
    if not units:
        raise InputError("This selection has no units to model.")
    budget = number(payload, "budget", 0, 0, 1e9)
    demand = number(payload, "demand_change", 0, -50, 100)
    conversion = number(payload, "conversion_uplift", 0, 0, 50)
    inventory = number(payload, "inventory", None, 0, 1e9, nullable=True)
    revenue = sum(r["revenue"] for r in rows)
    profit = sum(r["profit"] for r in rows)
    desired = units * (1 + demand / 100) * (1 + conversion / 100)
    projected_units = min(desired, inventory) if inventory is not None else desired
    scale = projected_units / units
    projected_revenue = revenue * scale
    projected_profit = profit * scale - budget
    lookup = {(f["product_id"], f["metric"]): f for f in factors()}
    impacts = []
    for metric in METRICS:
        if metric == "units":
            continue
        base = sum_group(rows, metric, lookup)
        impacts.append(dict(metric=metric, label=METRICS[metric]["label"], unit=METRICS[metric]["unit"],
                            current=base["value"], projected=base["value"] * scale if base["value"] is not None else None,
                            coverage=base["coverage"]))
    inputs = dict(budget=budget, demand_change=demand, conversion_uplift=conversion, inventory=inventory)
    return dict(filters=filters, inputs=inputs,
        current=dict(units=units, revenue=revenue, profit=profit),
        projected=dict(units=projected_units, revenue=projected_revenue, profit=projected_profit),
        additional_units=projected_units - units, incremental_profit=projected_profit - profit,
        unmet_demand=max(0, desired - projected_units), inventory_limited=projected_units < desired,
        break_even_additional_units=budget / (profit / units) if profit > 0 else None,
        break_even_reachable=(projected_profit >= profit), impacts=impacts,
        model="Units = baseline units × (1 + demand change) × (1 + assumed conversion-driven sales uplift), capped at supplied total stock. Product mix and unit economics stay constant. Projected profit = baseline reported profit × unit scale − incremental marketing spend. No causal budget response or actual conversion rate is inferred.")


# ---------------------------------------------------------------------------
# FLASK APPLICATION AND ROUTES
# Routes return JSON. Chart libraries can consume these results later.
# ---------------------------------------------------------------------------
def create_app(database=None):
    server = Flask(__name__)
    server.json.sort_keys = False
    server.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    database_path = DATABASE_PATH if database is None else Path(database)
    server.config["VERDANT_DATABASE"] = str(database_path.expanduser().resolve())
    initialize_database(server.config["VERDANT_DATABASE"])

    @server.errorhandler(InputError)
    def invalid_input(error):
        return jsonify(error=str(error)), 400

    @server.errorhandler(404)
    def not_found(error):
        return jsonify(error="Route not found. Open / to see the available endpoints."), 404

    @server.errorhandler(413)
    def too_large(error):
        return jsonify(error="Request is too large; keep JSON below 64 KB."), 413

    @server.errorhandler(405)
    def wrong_method(error):
        return jsonify(error="This route needs a different HTTP method. Open / for the endpoint guide."), 405

    def json_body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise InputError("Send a JSON object with Content-Type: application/json.")
        return data

    @server.get("/api")
    def index():
        return jsonify(
            project="VERDANT · Planet Impact and Opportunity Lab",
            status="Flask + SQLite backend is running. Open /planet or /opportunity for the dashboards.",
            endpoints={
                "metadata": "/api/meta",
                "products": "/api/products",
                "category_units": "/api/units-by-category",
                "planet_impact": "/api/impact",
                "opportunity_lab": "/api/opportunities",
                "alerts": "/api/alerts",
                "impact_factors": "/api/impact/factors",
                "simulate_POST": "/api/scenarios/simulate",
                "saved_scenarios_GET_or_POST": "/api/scenarios",
            },
            filter_example="/api/impact?start=2026-01&end=2026-10&market=EG&metric=units",
            scenario_example={"filters": {"market": "EG"}, "demand_change": 10,
                              "conversion_uplift": 0, "budget": 1000, "inventory": None},
            notes=[
                "GET endpoints can be opened directly in your browser.",
                "POST endpoints accept JSON; the scenario example is an explicit assumption, not a prediction.",
                "Environmental estimates stay unavailable until documented product factors are supplied.",
                "The source workbook has no currency specification, traffic, conversion, stock or targets.",
            ],
        )

    @server.get("/api/meta")
    def api_meta():
        return jsonify(metadata())

    @server.get("/api/products")
    def api_products():
        return jsonify(metadata()["products"])

    @server.get("/api/units-by-category")
    def api_category_units():
        rows = sales_rows(parse_filters(request.args))
        result = [dict(category=name, units_sold=sum(r["units"] for r in group))
                  for name, group in grouped(rows, "category").items()]
        return jsonify(sorted(result, key=lambda r: -r["units_sold"]))

    @server.get("/api/impact")
    def api_impact():
        result = planet(parse_filters(request.args), request.args.get("metric", "units"))
        result["methodology"] = {
            "formula": "Recorded units × the selected product-specific per-unit factor.",
            "coverage": "Percentage of selected sold units with a factor, including explicitly entered zero factors.",
            "missing_factors": "Unavailable, not zero. Partial estimates exclude products without a factor.",
            "country_normalization": "Known contribution / all selected sold units in that market × 1,000. Compare alongside factor coverage.",
            "evidence": "All factors are team-provided; source, baseline, and notes are required but are not independently verified.",
            "scope": "A commercial estimation model, not a verified life-cycle assessment. Unrelated environmental units are never added together.",
            "currency": metadata()["currency_note"],
        }
        return jsonify(result)

    @server.get("/api/opportunities")
    def api_opportunities():
        result = opportunity(parse_filters(request.args))
        result["methodology"] = {
            "purpose": "Internal business prioritization; not a sustainability rating or a prediction.",
            "growth": "Latest 3 selected calendar months versus the preceding 3, using recorded units. No seasonal adjustment is applied.",
            "margin": "Recorded profit / recorded revenue × 100.",
            "footprint_gap": "100 − market share of units within the current selection.",
            "normalization": "Min–max 0–100 across eligible selected markets; identical values receive 50.",
            "interpretation": "A high relative score may still correspond to falling unit sales. Read the raw components with the score.",
            "score": "45% normalized growth + 35% normalized margin + 20% normalized footprint gap.",
            "availability": "All six comparison months and a positive prior unit baseline are required.",
            "limitations": "Traffic, conversion, inventory, green adoption and targets were not supplied.",
            "currency": metadata()["currency_note"],
        }
        return jsonify(result)

    @server.get("/api/alerts")
    def api_alerts():
        return jsonify(opportunity(parse_filters(request.args))["alerts"])

    @server.get("/api/impact/factors")
    def api_factors():
        return jsonify(factors())

    @server.post("/api/impact/factors")
    def api_save_factor():
        data = json_body()
        try:
            product_id = int(str(data.get("product_id", "")))
        except (TypeError, ValueError):
            raise InputError("Choose an integer product_id from /api/products.")
        if product_id not in [p["id"] for p in metadata()["products"]]:
            raise InputError("Unknown product.")
        metric = data.get("metric")
        if not isinstance(metric, str) or metric not in METRICS or metric == "units":
            raise InputError("Choose an environmental metric from /api/meta.")
        value = number(data, "value", None, 0, 1e6)
        if metric == "reusable_units" and value not in (0, 1):
            raise InputError("Reusable classification must be 1 (qualifies) or 0 (does not qualify).")
        texts = {}
        for key in ("source", "baseline", "notes"):
            text = data.get(key, "")
            if not isinstance(text, str) or not text.strip() or len(text) > 2000:
                raise InputError(f"Provide {key} (1–2,000 characters) to document the factor.")
            texts[key] = text.strip()
        con = write_connection()
        try:
            con.execute("""
                INSERT INTO verdant_impact_factors(product_id,metric,value,source,baseline,notes)
                VALUES(?,?,?,?,?,?) ON CONFLICT(product_id,metric) DO UPDATE SET
                value=excluded.value, source=excluded.source, baseline=excluded.baseline,
                notes=excluded.notes, updated_at=CURRENT_TIMESTAMP
            """, (product_id, metric, value, texts["source"], texts["baseline"], texts["notes"]))
            con.commit()
        finally:
            con.close()
        return jsonify(saved=True, product_id=product_id, metric=metric), 201

    @server.delete("/api/impact/factors/<int:product_id>/<metric>")
    def api_delete_factor(product_id, metric):
        con = write_connection()
        try:
            result = con.execute("DELETE FROM verdant_impact_factors WHERE product_id=? AND metric=?", (product_id, metric))
            deleted = result.rowcount > 0
            con.commit()
        finally:
            con.close()
        return jsonify(deleted=deleted)

    @server.post("/api/scenarios/simulate")
    def api_simulate():
        return jsonify(simulate(json_body()))

    @server.route("/api/scenarios", methods=["GET", "POST"])
    def api_scenarios():
        if request.method == "GET":
            con = write_connection()
            try:
                rows = [dict(r) for r in con.execute("SELECT * FROM verdant_scenarios ORDER BY id DESC LIMIT 30")]
            finally:
                con.close()
            for row in rows:
                row["inputs"] = json.loads(row.pop("inputs_json"))
                row["result"] = json.loads(row.pop("result_json"))
            return jsonify(rows)
        data = json_body()
        name = data.get("name", "")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
            raise InputError("Give the scenario a name of 1–80 characters.")
        result = simulate(data)
        inputs = dict(filters=result["filters"], **result["inputs"])
        con = write_connection()
        try:
            saved = con.execute("INSERT INTO verdant_scenarios(name,inputs_json,result_json) VALUES(?,?,?)",
                (name.strip(), json.dumps(inputs, allow_nan=False), json.dumps(result, allow_nan=False)))
            scenario_id = saved.lastrowid
            con.commit()
        finally:
            con.close()
        return jsonify(saved=True, id=scenario_id, result=result), 201

    @server.delete("/api/scenarios/<int:scenario_id>")
    def api_delete_scenario(scenario_id):
        con = write_connection()
        try:
            result = con.execute("DELETE FROM verdant_scenarios WHERE id=?", (scenario_id,))
            deleted = result.rowcount > 0
            con.commit()
        finally:
            con.close()
        return jsonify(deleted=deleted)

    from Dashboard import create_dashboard
    with server.app_context():
        create_dashboard(server, dict(meta=metadata, filters=parse_filters,
            impact=planet, opportunity=opportunity, simulate=simulate))
    # Dash's page catch-all must not turn invalid API methods into a page response.
    from werkzeug.routing import Map
    api_routes = Map([rule.empty() for rule in server.url_map.iter_rules()
                      if rule.rule == "/api" or rule.rule.startswith("/api/")])

    @server.before_request
    def validate_api_route():
        if request.path == "/api" or request.path.startswith("/api/"):
            api_routes.bind_to_environ(request.environ).match()
    return server


def initialize_database(path):
    """Check the existing sales DB, then add just the two tables our features need."""
    if not Path(path).is_file():
        raise FileNotFoundError(f"Database not found: {path}. Put verdant.db inside the data folder.")
    con = sqlite3.connect(path)
    try:
        tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"sales", "products", "branches"}.issubset(tables):
            raise ValueError("Database must contain the sales, products, and branches tables.")
        columns = {r[1] for r in con.execute("PRAGMA table_info(sales)")}
        if not ({"profit", "cost"} & columns):
            raise ValueError("The sales table needs either profit or cost.")
        con.executescript("""
            CREATE TABLE IF NOT EXISTS verdant_impact_factors (
                product_id INTEGER NOT NULL REFERENCES products(id),
                metric TEXT NOT NULL,
                value REAL NOT NULL CHECK(value >= 0),
                source TEXT NOT NULL,
                baseline TEXT NOT NULL,
                notes TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY(product_id, metric)
            );
            CREATE TABLE IF NOT EXISTS verdant_scenarios (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                inputs_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)
        con.commit()
    finally:
        con.close()


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, port=PORT)
