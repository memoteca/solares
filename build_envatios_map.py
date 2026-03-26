"""
Build interactive map showing Envatios XXIV (Phases I, II, III) solar plants
overlaid on existing PFot 172/195 data.

Uses BBOX queries to Spanish Catastro INSPIRE WFS, then filters to target parcels.
"""
import json
import time
import re
import requests
import xml.etree.ElementTree as ET
import geopandas as gpd
import folium

# ── Parcel references by phase ──────────────────────────────────────────

FASE_III_TORRES = {
    "28154A00609004", "28154A00603019", "28154A00601100", "28154A00603018",
    "28154A00603003", "28154A00603012", "28154A00600100", "28154A00603020",
    "28154A00600099", "28154A00603004", "28154A00603028", "28154A00600102",
    "28154A00603025", "28154A00603023", "28154A00603002", "28154A00503007",
    "28154A00603022", "28154A00503008", "28154A00603015", "28154A00603024",
    "28154A00600103", "28154A00603031", "28154A00603008", "28154A00603001",
    "28154A00509009", "28154A00603000", "28154A00603016", "28154A00503006",
    "28154A00141009", "28154A00503003", "28154A00500093", "28154A00503004",
    "28154A00503002", "28154A00503001", "28154A00500086", "28154A00509001",
    "28154A00503055", "28154A00609005", "28154A00503005", "28154A00500088",
    "28154A00503000", "28154A00503066", "28154A00500091", "28154A00503054",
    "28154A00500089", "28154A00109003", "28154A00600104", "28154A00650104",
    "28154A00640104", "28154A00610104", "28154A00609006", "28154A00609003",
    "28154A00609000", "28154A00500081", "28154A00203012", "28154A00100008",
    "28154A00500087", "28154A00540081", "28154A00530081", "28154A00509000",
    "28154A00503059", "28154A00509003", "28154A00500090", "28154A00100007",
    "28154A00503042", "28154A00209002", "28154A00500083", "28154A00503051",
    "28154A00510090", "28154A00100500", "28154A00503040", "28154A00503050",
    "28154A00513039", "28154A00503049", "28154A00203016", "28154A00510077",
    "28154A00209010", "28154A00503047", "28154A00509010", "28154A00503046",
    "28154A00513044", "28154A00509011", "28154A00209001",
}

# Fase I - Valdilecha polígonos 16-18
_f1_v16 = [885, 907, 9007, 908]
_f1_v18 = [33, 34, 400, 35, 32, 402, 36, 27, 430, 31, 74, 29, 77, 28, 75, 30, 39, 76, 78, 73]
FASE_I_VALDILECHA = (
    {f"28165A016{p:05d}" for p in _f1_v16} |
    {f"28165A018{p:05d}" for p in _f1_v18}
)

# Fase I - Mejorada polígonos 4, 5
_f1_m4 = [10021, 22, 18, 17, 21, 25, 2, 3, 9002, 9003, 9000]
_f1_m5 = [17, 46, 50, 47, 48, 49, 52, 53, 54, 55, 56, 57]
FASE_I_MEJORADA = (
    {f"28084A004{p:05d}" for p in _f1_m4} |
    {f"28084A005{p:05d}" for p in _f1_m5}
)

# Fase II - Valdilecha polígonos 18, 20, 21
_f2_v18 = [
    188, 197, 190, 196, 189, 187, 404, 192, 198, 193, 185, 195, 199, 191,
    140, 184, 186, 207, 203, 182, 136, 137, 138, 183, 141, 200, 204, 132,
    181, 180, 202, 205, 179, 215, 131, 129, 146, 406, 149, 397, 206, 396,
    142, 214, 128, 150, 151, 201, 395, 147, 9011, 148, 433, 213, 172, 216,
    178, 434, 127, 152, 145, 258, 219, 252, 211, 217, 212, 173, 227, 125,
    130, 153, 257, 259, 210, 171, 407, 228, 124, 174, 143, 144, 412, 209,
    229, 218, 409, 117, 260, 239, 170, 154, 435, 123, 226, 408, 224, 240,
    177, 256, 235, 222, 169, 176, 115, 155, 410, 238, 175, 223, 230, 220,
    221, 231, 165, 168, 236, 251, 394, 246, 261, 156, 113, 225, 164, 167,
    245, 166, 253, 157, 250, 241, 255, 9001, 237, 163, 234, 242, 9005, 159,
]
_f2_v21 = [76, 9002, 77, 9001, 75, 79, 78, 9009, 9006, 95, 97, 2, 96, 1]
_f2_v20 = [21, 9001, 107, 9010, 20]
FASE_II_VALDILECHA = (
    {f"28165A018{p:05d}" for p in _f2_v18} |
    {f"28165A021{p:05d}" for p in _f2_v21} |
    {f"28165A020{p:05d}" for p in _f2_v20}
)

# Fase II - Mejorada polígonos 3-6
_f2_m3 = [20, 10019]
_f2_m4 = [9002, 2]
_f2_m5 = [36, 28, 39, 31, 32, 37, 38, 44, 40, 42, 41, 43, 45, 51, 9004, 9003, 54, 55]
_f2_m6 = [46, 9001, 28, 29, 35, 42, 30, 11, 25, 31, 34, 33, 10, 37, 9, 32, 9002, 6, 39, 7, 8]
FASE_II_MEJORADA = (
    {f"28084A003{p:05d}" for p in _f2_m3} |
    {f"28084A004{p:05d}" for p in _f2_m4} |
    {f"28084A005{p:05d}" for p in _f2_m5} |
    {f"28084A006{p:05d}" for p in _f2_m6}
)

# All target references
ALL_TARGETS = {
    "Fase III": FASE_III_TORRES,
    "Fase I": FASE_I_VALDILECHA | FASE_I_MEJORADA,
    "Fase II": FASE_II_VALDILECHA | FASE_II_MEJORADA,
}
ALL_REFS = FASE_III_TORRES | FASE_I_VALDILECHA | FASE_I_MEJORADA | FASE_II_VALDILECHA | FASE_II_MEJORADA

# ── BBOX tiles for querying ─────────────────────────────────────────────
# Each tile: (label, south, west, north, east)
TILES = [
    # Torres de la Alameda - polígonos 1,2,5,6 (around 40.43, -3.38)
    ("Torres N", 40.43, -3.41, 40.46, -3.36),
    ("Torres S", 40.41, -3.41, 40.44, -3.36),
    ("Torres W", 40.42, -3.44, 40.46, -3.40),
    # Valdilecha - polígonos 16-21 (around 40.28, -3.32)
    ("Valdilecha NW", 40.28, -3.35, 40.30, -3.32),
    ("Valdilecha NE", 40.28, -3.32, 40.30, -3.29),
    ("Valdilecha SW", 40.26, -3.35, 40.28, -3.32),
    ("Valdilecha SE", 40.26, -3.32, 40.28, -3.29),
    ("Valdilecha W",  40.27, -3.36, 40.30, -3.33),
    # Mejorada del Campo - polígonos 3-6 (around 40.40, -3.47)
    ("Mejorada N", 40.40, -3.50, 40.42, -3.44),
    ("Mejorada S", 40.38, -3.50, 40.41, -3.44),
    ("Mejorada C", 40.39, -3.48, 40.41, -3.45),
]


def query_wfs_bbox(south, west, north, east, max_count=5000):
    """Query Catastro INSPIRE WFS with BBOX."""
    url = (
        "https://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx"
        f"?service=WFS&version=2.0.0&request=GetFeature"
        f"&typeNames=cp:CadastralParcel"
        f"&srsName=EPSG:4326"
        f"&BBOX={south},{west},{north},{east},EPSG:4326"
        f"&count={max_count}"
    )
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return r.text


def parse_wfs_parcels(xml_text, target_refs):
    """Parse WFS GML, return dict: ref -> list of (lon, lat) coords."""
    results = {}
    try:
        root = ET.fromstring(xml_text.encode('latin-1'))
    except ET.ParseError:
        return results

    ns_cp = "http://inspire.ec.europa.eu/schemas/cp/4.0"
    ns_gml = "http://www.opengis.net/gml/3.2"
    ns_wfs = "http://www.opengis.net/wfs/2.0"

    for member in root.iter(f'{{{ns_wfs}}}member'):
        ref_el = member.find(f'.//{{{ns_cp}}}nationalCadastralReference')
        if ref_el is None:
            continue
        ref = ref_el.text
        if ref not in target_refs:
            continue

        pos_list = member.find(f'.//{{{ns_gml}}}posList')
        if pos_list is None or not pos_list.text:
            continue

        vals = pos_list.text.strip().split()
        coords = []
        for i in range(0, len(vals) - 1, 2):
            lat, lon = float(vals[i]), float(vals[i + 1])
            coords.append((lon, lat))

        if len(coords) >= 3:
            results[ref] = coords

    return results


def build_map():
    print("Loading PFot shapefiles...")
    pfot195 = gpd.read_file('data/pfot195_gis/PEI-PFot-195_shp_mail/Pfot_195_PSFV.shp').to_crs(4326)
    pfot172 = gpd.read_file('data/pfot172/capas_gis/PFot_172_PFV.shp').to_crs(4326)

    # Query all tiles
    all_found = {}  # ref -> coords
    for label, s, w, n, e in TILES:
        print(f"  Querying tile '{label}' ({s},{w} → {n},{e})...")
        try:
            xml = query_wfs_bbox(s, w, n, e)
            nm = re.search(r'numberMatched="(\d+)"', xml)
            total = nm.group(1) if nm else '?'
            parcels = parse_wfs_parcels(xml, ALL_REFS)
            new = {k: v for k, v in parcels.items() if k not in all_found}
            all_found.update(new)
            print(f"    Total parcels: {total}, matched: {len(parcels)}, new: {len(new)}")
        except Exception as ex:
            print(f"    ERROR: {ex}")
        time.sleep(1)

    # Summary by phase
    for phase, refs in ALL_TARGETS.items():
        found = sum(1 for r in refs if r in all_found)
        print(f"\n{phase}: {found}/{len(refs)} parcels found")

    print(f"\nTotal unique parcels found: {len(all_found)}")

    # ── Build folium map ────────────────────────────────────────────────
    m = folium.Map(location=[40.36, -3.40], zoom_start=11, tiles='CartoDB positron')

    folium.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='Esri', name='Satélite', overlay=False
    ).add_to(m)
    folium.TileLayer('CartoDB positron', name='Mapa claro').add_to(m)

    phase_colors = {"Fase I": "#3498db", "Fase II": "#f39c12", "Fase III": "#e74c3c"}
    phase_labels = {
        "Fase I":   "82.6 MW · Valdilecha + Mejorada",
        "Fase II":  "82.6 MW · Valdilecha + Mejorada",
        "Fase III": "70.8 MW · Torres de la Alameda",
    }

    # Add Envatios parcels
    for phase, refs in ALL_TARGETS.items():
        color = phase_colors[phase]
        fg = folium.FeatureGroup(name=f"Envatios XXIV {phase} ({phase_labels[phase]})")
        count = 0
        for ref in refs:
            if ref not in all_found:
                continue
            coords = all_found[ref]
            folium.Polygon(
                locations=[(lat, lon) for lon, lat in coords],
                color=color, weight=1, fill=True,
                fill_color=color, fill_opacity=0.5,
                popup=f"<b>{ref}</b><br>Envatios XXIV {phase}",
            ).add_to(fg)
            count += 1
        fg.add_to(m)

    # Add PFot 195
    pfot_colors = {
        'PSFV Abeto Solar': '#c0392b', 'PSFV Cerezo Solar': '#27ae60',
        'PSFV Goleta Solar': '#2980b9', 'PSFV Grillete Solar': '#8e44ad',
        'PSFV Portalon Solar': '#c0392b', 'PSFV Quilla Solar': '#16a085',
        'PSFV Spinnaker Solar': '#2980b9',
    }

    for gdf, pfot_label in [(pfot195, "195"), (pfot172, "172")]:
        fg = folium.FeatureGroup(name=f"PFot-{pfot_label} (IGNIS)")
        for _, row in gdf.iterrows():
            name = row['Nombre']
            c = pfot_colors.get(name, '#666')
            geo = json.loads(gpd.GeoSeries([row.geometry]).to_json())
            folium.GeoJson(
                geo,
                style_function=lambda x, c=c: {
                    'fillColor': c, 'color': c, 'weight': 2,
                    'fillOpacity': 0.25, 'dashArray': '5,5'
                },
                tooltip=f"PFot-{pfot_label}: {name}",
            ).add_to(fg)
        fg.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)

    # Legend
    legend = """
    <div style="position:fixed;bottom:20px;left:20px;z-index:1000;background:white;
         border:2px solid grey;border-radius:5px;padding:10px;font-size:11px;
         font-family:Arial;max-width:340px;max-height:80vh;overflow-y:auto;">
    <b style="font-size:14px;">Plantas Solares — Corredor del Henares</b><br>
    <span style="font-size:10px;">Envatios XXIV (Smartenergy) + PFot 172/195 (IGNIS)</span>
    <hr style="margin:4px 0;">
    <b>ENVATIOS XXIV (Smartenergy) — parcelas:</b><br>
    <i style="background:#3498db;width:12px;height:12px;display:inline-block;opacity:0.6;"></i>
     Fase I — 82.6 MW · Valdilecha + Mejorada (328 ha)<br>
    <i style="background:#f39c12;width:12px;height:12px;display:inline-block;opacity:0.6;"></i>
     Fase II — 82.6 MW · Valdilecha + Mejorada (293 ha)<br>
    <i style="background:#e74c3c;width:12px;height:12px;display:inline-block;opacity:0.6;"></i>
     Fase III — 70.8 MW · Torres de la Alameda (143 ha)<br>
    <hr style="margin:4px 0;">
    <b>IGNIS / TotalEnergies — perímetro:</b> <span style="font-size:10px;">(discontinuo)</span><br>
    <i style="background:#c0392b;width:12px;height:12px;display:inline-block;opacity:0.3;border:1px dashed;"></i> Abeto / Portalón
    <i style="background:#27ae60;width:12px;height:12px;display:inline-block;opacity:0.3;border:1px dashed;"></i> Cerezo<br>
    <i style="background:#2980b9;width:12px;height:12px;display:inline-block;opacity:0.3;border:1px dashed;"></i> Goleta / Spinnaker
    <i style="background:#8e44ad;width:12px;height:12px;display:inline-block;opacity:0.3;border:1px dashed;"></i> Grillete
    <i style="background:#16a085;width:12px;height:12px;display:inline-block;opacity:0.3;border:1px dashed;"></i> Quilla<br>
    <hr style="margin:4px 0;">
    <span style="font-size:10px;">Fuente: BOE (parcelas Envatios), Catastro INSPIRE WFS (geometría)<br>
    Nota: algunas sub-parcelas pueden no tener geometría en Catastro</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend))

    title = """
    <div style="position:fixed;top:10px;left:50%;transform:translateX(-50%);z-index:1000;
         background:white;border:2px solid grey;border-radius:5px;padding:8px 15px;
         font-family:Arial;text-align:center;">
    <b style="font-size:15px;">Envatios XXIV (Smartenergy) + PFot 195/172 (IGNIS)</b><br>
    <span style="font-size:11px;">~236 MW + ~525 MW · Valdilecha · Torres de la Alameda · Mejorada del Campo</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(title))

    # Fit bounds
    all_lats, all_lons = [], []
    for coords in all_found.values():
        for lon, lat in coords:
            all_lats.append(lat)
            all_lons.append(lon)
    for gdf in [pfot195, pfot172]:
        b = gdf.total_bounds
        all_lons.extend([b[0], b[2]])
        all_lats.extend([b[1], b[3]])

    if all_lats:
        m.fit_bounds([[min(all_lats), min(all_lons)], [max(all_lats), max(all_lons)]])

    out = 'data/mapa_envatios_xxiv.html'
    m.save(out)
    print(f"\nMap saved to {out}")


if __name__ == '__main__':
    print("Building Envatios XXIV + PFot map...\n")
    build_map()
