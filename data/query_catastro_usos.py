"""
Query Spanish Catastro service for land use information on parcels
affected by solar plants (tipo == 'planta' or 'servidumbre').
"""
import time
import requests
import xml.etree.ElementTree as ET
import geopandas as gpd
import pandas as pd

NS = '{http://www.catastro.meh.es/}'

def parse_catastro_xml(xml_text):
    """Extract clase, uso, and subparcel details from Catastro XML response."""
    root = ET.fromstring(xml_text)

    # Check for errors
    err = root.find(f'.//{NS}err')
    if err is not None:
        cod = err.find(f'{NS}cod')
        des = err.find(f'{NS}des')
        return {
            'clase': 'ERROR',
            'uso': des.text if des is not None else f'Error {cod.text if cod else "unknown"}',
            'subparcelas': ''
        }

    bi = root.find(f'.//{NS}bi')
    if bi is None:
        return {'clase': 'NO_DATA', 'uso': 'NO_DATA', 'subparcelas': ''}

    # Clase: cn element (RU=Rústico, UR=Urbano)
    cn = bi.find(f'.//{NS}cn')
    clase_code = cn.text if cn is not None else ''
    clase_map = {'RU': 'Rústico', 'UR': 'Urbano'}
    clase = clase_map.get(clase_code, clase_code)

    # Uso principal
    luso = bi.find(f'.//{NS}luso')
    uso = luso.text if luso is not None else ''

    # Subparcels: collect all uses with areas
    subparcelas = []
    for spr in root.findall(f'.//{NS}spr'):
        dspr = spr.find(f'{NS}dspr')
        if dspr is not None:
            dcc = dspr.find(f'{NS}dcc')
            ssp = dspr.find(f'{NS}ssp')
            if dcc is not None and ssp is not None:
                subparcelas.append(f"{dcc.text} ({ssp.text} m2)")

    return {
        'clase': clase,
        'uso': uso,
        'subparcelas': ' | '.join(subparcelas)
    }


def main():
    print("Loading catastro_clasificado.gpkg...")
    gdf = gpd.read_file('/Users/jorge/claude/solares/data/catastro_clasificado.gpkg')
    filtered = gdf[gdf['tipo'].isin(['planta', 'servidumbre'])].copy()
    print(f"Parcels to query: {len(filtered)} (planta: {(filtered['tipo']=='planta').sum()}, servidumbre: {(filtered['tipo']=='servidumbre').sum()})")

    # Deduplicate by ref (some refs may repeat)
    refs_df = filtered[['nationalCadastralReference', 'tipo', 'areaValue']].drop_duplicates(subset='nationalCadastralReference')
    print(f"Unique refs: {len(refs_df)}")

    results = []
    total = len(refs_df)
    errors = 0
    t0 = time.time()

    for i, (_, row) in enumerate(refs_df.iterrows()):
        ref = row['nationalCadastralReference']
        tipo = row['tipo']
        area = row['areaValue']

        url = f'https://ovc.catastro.meh.es/ovcservweb/OVCSWLocalizacionRC/OVCCallejero.asmx/Consulta_DNPRC?Provincia=&Municipio=&RC={ref}'

        try:
            r = requests.get(url, timeout=15)
            r.raise_for_status()
            parsed = parse_catastro_xml(r.text)
        except Exception as e:
            parsed = {'clase': 'ERROR', 'uso': str(e), 'subparcelas': ''}
            errors += 1

        results.append({
            'ref_catastral': ref,
            'tipo': tipo,
            'clase': parsed['clase'],
            'uso': parsed['uso'],
            'subparcelas': parsed['subparcelas'],
            'superficie_m2': area
        })

        if (i + 1) % 25 == 0 or (i + 1) == total:
            elapsed = time.time() - t0
            rate = (i + 1) / elapsed
            eta = (total - i - 1) / rate if rate > 0 else 0
            print(f"  [{i+1}/{total}] {rate:.1f} req/s, ETA: {eta:.0f}s, errors: {errors}")

        time.sleep(0.3)

    df = pd.DataFrame(results)
    out_path = '/Users/jorge/claude/solares/data/catastro_usos.csv'
    df.to_csv(out_path, index=False)
    print(f"\nSaved {len(df)} rows to {out_path}")

    # Summary
    print("\n=== SUMMARY ===")
    print(f"\nBy clase:")
    print(df.groupby(['tipo', 'clase']).size().unstack(fill_value=0))
    print(f"\nBy uso:")
    print(df.groupby(['tipo', 'uso']).size().unstack(fill_value=0))
    print(f"\nErrors: {errors}")


if __name__ == '__main__':
    main()
