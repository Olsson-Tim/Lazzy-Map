# Plotta koordinater från Excel/CSV på en interaktiv karta

Detta Python-script läser koordinater (latitud/longitud) från en Excel-, CSV- eller TXT-fil och genererar en interaktiv karta i HTML-format.  
Kartan innehåller stöd för:

- Klustring av markörer för stora dataset
- Visning av popup-information
- Automatisk linjedragning mellan punkter (om tidsstämpel finns)
- Heatmap för mindre dataset
- Filtrering baserad på datum/tid

---

## Funktioner

- **Automatisk kolumnigenkänning** för latitud, longitud och tidsstämpel.
- **Stöd för europeiskt decimalformat** (komma som decimalavskiljare).
- **Interaktiv karta** med zoom, dragning och popup-fönster.
- **Klustring** för stora datamängder.
- **Datumfilter** för att visa punkter inom ett visst tidsintervall.
- **Heatmap** vid mindre dataset.

---

## Installation

1. Se till att du har Python 3 installerat.
2. Installera nödvändiga paket:

```bash
pip install pandas folium numpy openpyxl
```

---

## Användning

Grundläggande kommandosyntax:

```bash
python script.py <filväg> [alternativ]
```

### Argument

| Argument | Beskrivning | Standardvärde |
|----------|-------------|---------------|
| `file`   | Sökväg till Excel-, CSV- eller TXT-fil. | *Obligatoriskt* |
| `--sheet` | Namn på Excel-blad (valfritt). | Första bladet |
| `--lat-col` | Namn på kolumn med latitud. | Automatisk detektion |
| `--lon-col` | Namn på kolumn med longitud. | Automatisk detektion |
| `--time-col` | Namn på kolumn med tidsstämpel. | Automatisk detektion |
| `--output` | Namn på utdatafil (HTML-karta). | `map.html` |
| `--style` | Kartstil: `OpenStreetMap`, `Stamen Terrain`, `Stamen Toner`, `CartoDB positron` | `OpenStreetMap` |

---

### Exempel

#### Enkelt exempel
```bash
python script.py data.xlsx
```

#### Specificera kolumnnamn
```bash
python script.py data.xlsx --lat-col "Latitud" --lon-col "Longitud"
```

#### Specificera kartstil och utdatafil
```bash
python script.py data.csv --style "CartoDB positron" --output "min_karta.html"
```

---

## Stöd för filformat

- **Excel (.xlsx, .xls)** – via `pandas.read_excel`
- **CSV (.csv)** – med semikolon- eller kommaavgränsning
- **TXT (.txt)** – med semikolon- eller kommaavgränsning

---

## Resultat

När scriptet körs skapas en HTML-fil (standard: `map.html`).  
Du kan öppna denna fil i valfri webbläsare för att se den interaktiva kartan.

Om tidsstämpel finns i datan aktiveras **datumfilter** så att du kan visa punkter från en specifik period.

---

## Exempel på karta
- **Klustrade punkter** vid hög zoomnivå.
- **Heatmap** för mindre dataset.
- **Linje** mellan punkter i tidsordning.

---

## Licens

Fri att använda och modifiera.
