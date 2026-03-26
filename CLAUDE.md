# Proyecto: Plantas Solares

## Contexto

Seguimiento de proyectos de macroplantas solares fotovoltaicas que
afectan a zonas cercanas al usuario. Dos zonas de interés:

1. **Madrid este** (cuña A-2 / A-3): Torres de la Alameda, Pozuelo del
   Rey, Valdilecha, Villalbilla, Valverde de Alcalá, Nuevo Baztán
2. **Alicante**: Ibi, Castalla, Tibi (corredor del Maigmó), Alicante
   ciudad, Agost

Los artículos se publican en **memoteca.github.io** (GitHub Pages).

## Publicación

El sitio web está en `../statisticspeek/` (nombre de directorio heredado).

Para publicar:
1. `gh auth switch -u memoteca`
2. `cd ../statisticspeek && git add ... && git commit && git push`
3. `gh auth switch -u jorgemelis`

El repo es `memoteca/memoteca.github.io`. Posts en `_posts/`, assets en
`assets/`.

## Permisos de ejecución

### Consulta de fuentes
Claude puede consultar libremente:
- BOE (boe.es)
- Catastro (catastro.meh.es, ovc.catastro.meh.es) — INSPIRE WFS
- Delegación del Gobierno Madrid (mpt.gob.es)
- Comunidad de Madrid (comunidad.madrid)
- BOCM (bocm.es)
- Generalitat Valenciana (gva.es)
- Prensa local (todoalicante.es, alicanteplaza.es, miracorredor.tv, etc.)

### Escritura de ficheros
Claude puede escribir en:
- Este directorio y subdirectorios
- `../statisticspeek/` (sitio web memoteca)
- `../statisticspeek/assets/` (mapas y recursos)

### Lo que NO está autorizado (preguntar antes)
- Borrar datos originales (shapefiles, GML, CSV)
- Operaciones git destructivas
- Escribir fuera de los directorios listados

## Preferencias técnicas

- **Python 3** con entorno virtual en `.venv/`
- **GeoPandas** + **Folium** para mapas
- **Código y comentarios** en inglés
- **Comunicación** en español

## Estructura

```
solares/
├── CLAUDE.md              <- Este fichero
├── build_envatios_map.py  <- Script principal de mapas (Folium)
├── .venv/                 <- Entorno virtual Python
└── data/
    ├── catastro_usos.csv           <- Usos del suelo (354 parcelas)
    ├── superficie_por_municipio.csv <- Resumen por municipio
    ├── query_catastro_usos.py      <- Helper consulta Catastro
    ├── catastro_clasificado.gpkg   <- Parcelas clasificadas
    ├── servidumbres.gpkg           <- Solo servidumbres
    ├── catastro_*.gml              <- Datos INSPIRE descargados
    ├── mapa_envatios_xxiv.html     <- Mapa interactivo principal
    ├── mapa_pfot195_172_completo.html
    ├── pfot195_gis/                <- Shapefiles IGNIS PFot-195
    ├── pfot172/                    <- Shapefiles IGNIS PFot-172
    └── pfot195_planos/             <- PDFs planimetría
```

## Artículos publicados

- `memoteca.github.io/2026/03/25/plantas-solares-corredor-henares.html` — Madrid este
- `memoteca.github.io/2026/03/25/plantas-solares-alicante-maigmo.html` — Alicante
