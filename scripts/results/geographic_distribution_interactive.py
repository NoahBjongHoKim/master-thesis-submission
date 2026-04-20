#!/usr/bin/env python3
"""
Results Section 4 — Geographic Distribution (Interactive HTML).

Generates a self-contained HTML file with:
  - Choropleth: diverging Blue→Red log scale (net bilateral adaptation finance)
  - Hover: hovering a country highlights only its flow arcs + connected countries
  - Tooltip: shows country name, received / committed / net values

Output: reports/figures/geographic_distribution/fig1_interactive.html

No Plotly/Bokeh needed — uses D3 v7 loaded from CDN.
Data is embedded as JSON in the HTML file.

Usage:
    python scripts/results/geographic_distribution_interactive.py
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import polars as pl
from shapely.geometry import mapping

from mt_module.analysis import DataLoader
from mt_module.config import FIGURES_DIR
from mt_module.viz.maps import (
    SHAPEFILE,
    BI_MULTI_BILATERAL,
    EU_DONOR_NAME,
    _ISO_COL,
    _load_donor_mapping,
    _load_recipient_mapping,
)

warnings.filterwarnings("ignore", category=UserWarning)

OUT_DIR = FIGURES_DIR / "geographic_distribution"
OUT_DIR.mkdir(parents=True, exist_ok=True)

USD_TO_BILLION = 1e3


# ── ISO3 helper ────────────────────────────────────────────────────────────────

def _resolve_iso(row) -> str:
    if row[_ISO_COL] == "-99" and "ISO_A3_EH" in row.index:
        return row["ISO_A3_EH"]
    return row[_ISO_COL]


# ── Data loading ───────────────────────────────────────────────────────────────

def load_data() -> pl.DataFrame:
    loader = DataLoader()
    df = loader.load_dataset("2023_all")
    df = df.filter(pl.col("USD_Commitment") > 0)
    df = df.filter(pl.col("Bi_Multi").is_in(list(BI_MULTI_BILATERAL)))
    return df


# ── Aggregation (reused from static script) ────────────────────────────────────

def build_recipient_finance(df: pl.DataFrame) -> dict[str, float]:
    countries, regions, skip = _load_recipient_mapping()
    df2 = df.with_columns(
        (pl.col("USD_Commitment") * pl.col("adaptation_share").fill_null(0.0)).alias("_af")
    ).select(["RecipientName", "_af"])
    result: dict[str, float] = {}
    for (recipient, val) in df2.iter_rows():
        name = str(recipient).strip() if recipient is not None else ""
        if not name or name in skip:
            continue
        if name in countries:
            iso3s = [countries[name]]
        elif name in regions:
            iso3s = regions[name]
        else:
            continue
        w = 1.0 / len(iso3s)
        v = float(val) if val is not None else 0.0
        for iso3 in iso3s:
            result[iso3] = result.get(iso3, 0.0) + v * w
    return result


def build_donor_finance(df: pl.DataFrame) -> dict[str, float]:
    iso3_map = _load_donor_mapping()
    df2 = df.with_columns(
        (pl.col("USD_Commitment") * pl.col("adaptation_share").fill_null(0.0)).alias("_af")
    ).select(["DonorName", "_af"])
    result: dict[str, float] = {}
    for (donor, val) in df2.iter_rows():
        name = str(donor).strip() if donor is not None else ""
        if name == EU_DONOR_NAME:
            continue
        iso3 = iso3_map.get(name)
        if iso3:
            result[iso3] = result.get(iso3, 0.0) + (float(val) if val is not None else 0.0)
    return result


def build_donor_recipient_flows(df: pl.DataFrame) -> list[dict]:
    """Return list of {donor, recipient, value} dicts, aggregated by ISO3 pair."""
    iso3_donors = _load_donor_mapping()
    countries_r, regions_r, skip_r = _load_recipient_mapping()
    df2 = df.with_columns(
        (pl.col("USD_Commitment") * pl.col("adaptation_share").fill_null(0.0)).alias("_af")
    ).select(["DonorName", "RecipientName", "_af"])
    flows: dict[tuple[str, str], float] = {}
    for (donor, recipient, val) in df2.iter_rows():
        dname = str(donor).strip() if donor is not None else ""
        rname = str(recipient).strip() if recipient is not None else ""
        if dname == EU_DONOR_NAME or not dname or not rname or rname in skip_r:
            continue
        d_iso = iso3_donors.get(dname)
        if not d_iso:
            continue
        if rname in countries_r:
            r_iso3s = [countries_r[rname]]
        elif rname in regions_r:
            r_iso3s = regions_r[rname]
        else:
            continue
        v = float(val) if val is not None else 0.0
        w = 1.0 / len(r_iso3s)
        for r_iso in r_iso3s:
            if d_iso != r_iso:
                key = (d_iso, r_iso)
                flows[key] = flows.get(key, 0.0) + v * w
    return [
        {"donor": d, "recipient": r, "value": round(v, 3)}
        for (d, r), v in flows.items()
        if v > 0
    ]


# ── GeoJSON export ─────────────────────────────────────────────────────────────

def build_geojson(
    world: gpd.GeoDataFrame,
    received: dict[str, float],
    committed: dict[str, float],
) -> dict:
    """
    Build a GeoJSON FeatureCollection with per-country data attached as properties.
    Simplifies geometry slightly to keep file size manageable.
    """
    world_s = world.copy()
    world_s["geometry"] = world_s["geometry"].simplify(0.3, preserve_topology=True)

    features = []
    for _, row in world_s.iterrows():
        iso3 = row["_iso"]
        rec  = received.get(iso3, 0.0)
        com  = committed.get(iso3, 0.0)
        net  = rec - com
        features.append({
            "type": "Feature",
            "id": iso3,
            "properties": {
                "iso3":      iso3,
                "name":      row["NAME"],
                "received":  round(rec, 3),
                "committed": round(com, 3),
                "net":       round(net, 3),
            },
            "geometry": mapping(row["geometry"]) if row["geometry"] else None,
        })
    return {"type": "FeatureCollection", "features": features}


# ── HTML generation ────────────────────────────────────────────────────────────

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Bilateral Climate Adaptation Finance — Net Flows (2023)</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: #f8f9fa;
    font-family: Helvetica, Arial, sans-serif;
    display: flex; flex-direction: column; align-items: center;
    min-height: 100vh;
  }
  h1 { margin: 18px 0 4px; font-size: 15px; font-weight: 600; color: #1a1a1a; text-align: center; }
  p.subtitle { font-size: 11px; color: #555; margin-bottom: 10px; text-align: center; }
  #map-wrap { position: relative; width: 96vw; max-width: 1400px; }
  svg#map {
    width: 100%; height: auto; display: block;
    background: #eaf2fb; border-radius: 6px;
    box-shadow: 0 1px 6px rgba(0,0,0,0.12);
  }
  path.country { stroke: #aaa; stroke-width: 0.25px; transition: opacity 0.15s; }
  path.country.dimmed { opacity: 0.15; }
  path.country.highlighted { stroke: #333; stroke-width: 1px; }
  path.arc { fill: none; pointer-events: none; opacity: 0; transition: opacity 0.15s; }
  path.arc.visible { opacity: 0.7; }
  #legend {
    position: absolute; bottom: 28px; left: 50%; transform: translateX(-50%);
    background: rgba(255,255,255,0.88); border-radius: 5px; padding: 6px 12px;
    font-size: 10px; color: #333; box-shadow: 0 1px 4px rgba(0,0,0,0.15);
    display: flex; align-items: center; gap: 8px; pointer-events: none;
  }
  #legend svg { display: block; }
  #tooltip {
    position: fixed; pointer-events: none;
    background: rgba(255,255,255,0.95); border: 1px solid #ccc; border-radius: 5px;
    padding: 8px 12px; font-size: 12px; color: #222;
    box-shadow: 0 2px 8px rgba(0,0,0,0.18); display: none; max-width: 220px; line-height: 1.6;
  }
  #tooltip strong { font-size: 13px; display: block; margin-bottom: 2px; }
  .tt-donor  { color: #2166AC; font-weight: 600; }
  .tt-recip  { color: #B2182B; font-weight: 600; }
  .tt-net-pos { color: #B2182B; }
  .tt-net-neg { color: #2166AC; }
  p.footnote { font-size: 10px; color: #888; margin: 6px 0 14px; text-align: center; }
</style>
</head>
<body>
<h1>Geographic Distribution of Bilateral Climate Adaptation Finance — Net Flows (2023)</h1>
<p class="subtitle">
  Default: <span style="color:#2166AC;font-weight:600">Blue = net donor</span>, <span style="color:#B2182B;font-weight:600">Red = net recipient</span> &nbsp;&middot;&nbsp;
  On hover: colours show flow size to/from that country — <span style="color:#B2182B;font-weight:600">Red = receives from hovered</span>, <span style="color:#2166AC;font-weight:600">Blue = donates to hovered</span>
</p>
<div id="map-wrap">
  <svg id="map" viewBox="0 0 960 500"></svg>
  <div id="legend">
    <span>Net donor</span>
    <svg width="180" height="14">
      <defs>
        <linearGradient id="lg" x1="0" x2="1" y1="0" y2="0">
          <stop offset="0%"   stop-color="#2166AC"/>
          <stop offset="50%"  stop-color="#f7f7f7"/>
          <stop offset="100%" stop-color="#B2182B"/>
        </linearGradient>
      </defs>
      <rect x="0" y="0" width="180" height="14" fill="url(#lg)" rx="2"/>
    </svg>
    <span>Net recipient</span>
  </div>
</div>
<div id="tooltip"></div>
<p class="footnote">
  Weighted adaptation finance = adaptation_share &times; USD_Commitment (USD million) &nbsp;&middot;&nbsp;
  Bilateral ODA only (Bi_Multi &isin; {1,3,7,8}) &nbsp;&middot;&nbsp; EU Institutions excluded &nbsp;&middot;&nbsp;
  Log-symmetric colour scale
</p>
<script src="https://cdn.jsdelivr.net/npm/d3@7/dist/d3.min.js"></script>
<script>
const GEOJSON = /*__GEOJSON__*/null;
const FLOWS   = /*__FLOWS__*/null;
const STATS   = /*__STATS__*/null;

// Index flows by country
const flowsByCountry = {};
FLOWS.forEach(f => {
  if (!flowsByCountry[f.donor])     flowsByCountry[f.donor]     = {asdonor:[], asrecipient:[]};
  if (!flowsByCountry[f.recipient]) flowsByCountry[f.recipient] = {asdonor:[], asrecipient:[]};
  flowsByCountry[f.donor].asdonor.push(f);
  flowsByCountry[f.recipient].asrecipient.push(f);
});

// Colour scale (log-symmetric diverging)
const netVals = GEOJSON.features.map(f => f.properties.net).filter(v => v !== 0);
const absMax  = d3.max(netVals.map(Math.abs));
const LINTHRESH = Math.max(absMax * 0.01, 1);
function symlog(x) { return Math.sign(x) * Math.log1p(Math.abs(x) / LINTHRESH); }
const symMax = symlog(absMax);

const colorScale = d3.scaleSequential()
  .domain([-symMax, symMax])
  .interpolator(d3.interpolateRdBu)
  .clamp(true);

function countryColor(net) {
  if (net === 0) return "#D8D8D8";
  return colorScale(-symlog(net));
}

// Projection
const projection = d3.geoNaturalEarth1().scale(153).translate([480, 250]);
const path = d3.geoPath().projection(projection);

// Centroids
const centroids = {};
GEOJSON.features.forEach(f => {
  const c = path.centroid(f);
  if (!isNaN(c[0])) centroids[f.properties.iso3] = c;
});

const svg          = d3.select("#map");
const arcGroup     = svg.append("g").attr("class", "arcs");
const countryGroup = svg.append("g").attr("class", "countries");

// Draw countries
countryGroup.selectAll("path.country")
  .data(GEOJSON.features).join("path")
  .attr("class", "country")
  .attr("id", d => "c-" + d.properties.iso3)
  .attr("d", path)
  .attr("fill", d => countryColor(d.properties.net))
  .on("mouseenter", onEnter)
  .on("mousemove",  onMove)
  .on("mouseleave", onLeave);

// Draw arcs (hidden by default, shown on hover)
function arcPath(d, r) {
  const p0 = centroids[d], p1 = centroids[r];
  if (!p0 || !p1) return "";
  const mx = (p0[0]+p1[0])/2, my = (p0[1]+p1[1])/2;
  const dx = p1[0]-p0[0], dy = p1[1]-p0[1];
  const len = Math.hypot(dx, dy) || 1;
  const cx = mx + (-dy/len)*len*0.22;
  const cy = my + ( dx/len)*len*0.22;
  return `M${p0[0]},${p0[1]} Q${cx},${cy} ${p1[0]},${p1[1]}`;
}

arcGroup.selectAll("path.arc")
  .data(FLOWS).join("path")
  .attr("class", "arc")
  .attr("id", d => `arc-${d.donor}-${d.recipient}`)
  .attr("d",  d => arcPath(d.donor, d.recipient))
  .attr("stroke-linecap", "round")
  .style("stroke", "#333333")
  .style("stroke-width", "0.8px");

// ── Tooltip & interactions ────────────────────────────────────────────────────
const tooltip = d3.select("#tooltip");

function fmt(v) {
  if (v >= 1000) return "$" + (v/1000).toFixed(1) + "B";
  return "$" + v.toFixed(1) + "M";
}

// Log-safe symlog using the hover context's own absMax
function symlogCtx(x, linthresh) {
  return Math.sign(x) * Math.log1p(Math.abs(x) / linthresh);
}

function onEnter(event, d) {
  const iso   = d.properties.iso3;
  const p     = d.properties;
  const links = flowsByCountry[iso] || {asdonor:[], asrecipient:[]};

  // Build per-country flow value relative to hovered country:
  //   positive → hovered country sends money TO this country (recipient gets red)
  //   negative → this country sends money TO hovered country (donor gets blue)
  const flowTo   = {};  // iso → value hovered sends to them
  const flowFrom = {};  // iso → value they send to hovered
  links.asdonor.forEach(f     => { flowTo[f.recipient]   = (flowTo[f.recipient]   || 0) + f.value; });
  links.asrecipient.forEach(f => { flowFrom[f.donor]     = (flowFrom[f.donor]     || 0) + f.value; });

  // Net from perspective of the OTHER country:
  //   if hovered donates TO them → positive (red) for that country
  //   if they donate TO hovered  → negative (blue) for that country
  const netCtx = {};
  Object.entries(flowTo).forEach(([c, v])   => { netCtx[c] = (netCtx[c] || 0) + v;  });
  Object.entries(flowFrom).forEach(([c, v]) => { netCtx[c] = (netCtx[c] || 0) - v; });

  // Build a fresh log-symmetric scale from this hover context's values
  const ctxVals = Object.values(netCtx).filter(v => v !== 0);
  const ctxAbsMax = ctxVals.length ? d3.max(ctxVals.map(Math.abs)) : 1;
  const ctxLinthresh = Math.max(ctxAbsMax * 0.01, 1);
  const ctxSymMax = symlogCtx(ctxAbsMax, ctxLinthresh);

  const ctxColorScale = d3.scaleSequential()
    .domain([-ctxSymMax, ctxSymMax])
    .interpolator(d3.interpolateRdBu)
    .clamp(true);

  function ctxColor(iso3) {
    const v = netCtx[iso3];
    if (!v) return "#D8D8D8";
    return ctxColorScale(-symlogCtx(v, ctxLinthresh));
  }

  // Recolour all countries
  d3.selectAll("path.country").attr("fill", feat => {
    const c = feat.properties.iso3;
    if (c === iso) return "#FFD700";  // hovered country: gold outline fill
    if (netCtx[c] !== undefined) return ctxColor(c);
    return "#E0E0E0";  // unconnected: light grey
  });

  // Highlight hovered border
  d3.selectAll("path.country")
    .style("opacity", feat => feat.properties.iso3 === iso ? 1 : (netCtx[feat.properties.iso3] !== undefined ? 1 : 0.35));

  // Show arcs
  d3.selectAll("path.arc")
    .filter(f => f.donor === iso || f.recipient === iso)
    .classed("visible", true);

  // Tooltip
  const netSign = p.net >= 0 ? "+" : "";
  const netCls  = p.net >= 0 ? "tt-net-pos" : "tt-net-neg";
  tooltip.style("display", "block").html(
    `<strong>${p.name}</strong>` +
    `<span class="tt-recip">Received: ${fmt(p.received)}</span>` +
    `<span class="tt-donor">Committed: ${fmt(p.committed)}</span>` +
    `<span class="${netCls}">Net: ${netSign}${fmt(Math.abs(p.net))} (${p.net >= 0 ? "net recipient" : "net donor"})</span>` +
    `<span style="color:#888;font-size:10px">${links.asdonor.length} recipient${links.asdonor.length !== 1?"s":""} &middot; ${links.asrecipient.length} donor${links.asrecipient.length !== 1?"s":""}</span>`
  );
}

function onMove(event) {
  tooltip.style("left", (event.clientX + 14) + "px").style("top", (event.clientY - 10) + "px");
}

function onLeave() {
  // Restore original global colours
  d3.selectAll("path.country")
    .attr("fill", d => countryColor(d.properties.net))
    .style("opacity", 1);
  d3.selectAll("path.arc").classed("visible", false);
  tooltip.style("display", "none");
}
</script>
</body>
</html>"""


# ── Main ───────────────────────────────────────────────────────────────────────

def generate(output_path: Path | None = None) -> Path:
    if output_path is None:
        output_path = OUT_DIR / "fig1_interactive.html"

    print("Loading data …")
    df = load_data()
    print(f"  {len(df):,} bilateral rows loaded")

    print("Aggregating finance …")
    received  = build_recipient_finance(df)
    committed = build_donor_finance(df)
    flows     = build_donor_recipient_flows(df)
    print(f"  {len(flows):,} donor–recipient pairs")

    print("Building GeoJSON …")
    world = gpd.read_file(SHAPEFILE)
    world["_iso"] = world.apply(_resolve_iso, axis=1)
    # Exclude Antarctica
    world = world[world["NAME"] != "Antarctica"]
    geojson = build_geojson(world, received, committed)

    stats = {
        "total_received":  round(sum(received.values())  / USD_TO_BILLION, 2),
        "total_committed": round(sum(committed.values()) / USD_TO_BILLION, 2),
        "n_projects":      len(df),
    }

    print("Writing HTML …")
    html = HTML_TEMPLATE
    html = html.replace("/*__GEOJSON__*/null", json.dumps(geojson, separators=(",", ":")))
    html = html.replace("/*__FLOWS__*/null",   json.dumps(flows,   separators=(",", ":")))
    html = html.replace("/*__STATS__*/null",   json.dumps(stats,   separators=(",", ":")))
    output_path.write_text(html, encoding="utf-8")
    print(f"  Saved to {output_path}")
    return output_path


if __name__ == "__main__":
    generate()
