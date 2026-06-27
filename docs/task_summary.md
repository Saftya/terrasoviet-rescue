# TerraSoviet Data Rescue — Hackathon Task Summary

Goal: build an automated scalable pipeline for Soviet geological data rescue.

Allowed tracks:
- Track 1: NLP / Document AI — OCR scanned geological reports, extract text, tables, geological entities, output structured JSON or Markdown.
- Track 2: Map vectorization — process raster historical maps, detect map objects, export GeoJSON/Shapefile.
- Track 3: Georeferencing / coordinate transformation — extract coordinates from text/maps, transform old Soviet datum Pulkovo 1942 EPSG:4284 to WGS84 EPSG:4326, export GeoJSON.

Evaluation:
- Data quality and accuracy: 35%
- Automation and scalability: 25%
- Innovation / technology use: 20%
- Reproducibility: 10%
- README and value: 10%

Important:
- Judges will clone the GitHub repository and run it on a hidden similar dataset.
- No hardcoded local paths.
- Easy startup is critical.
- If full map vectorization is not implemented, do not claim full Track 2.
- Current recommended positioning: Track 1 + Track 3 bridge.