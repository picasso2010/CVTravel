import sys
import io
import requests
import re
import json5
import json

# UTF-8 kimenet kényszerítése a Windows parancssorban
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

url = "https://www.multitrans.ro/orarele/multitrans_menetrendek_web.html?lang=ro"
headers = {"User-Agent": "Mozilla/5.0"}

print("Adatok letöltése a hivatalos oldalról...")
response = requests.get(url, headers=headers)
response.encoding = 'utf-8'

match = re.search(r'const\s+STATIONS\s*=\s*(\[.*?\]);\s*$', response.text, re.DOTALL | re.MULTILINE)

if match:
    js_array_string = match.group(1)
    eredeti_adatok = json5.loads(js_array_string)
    
    # Itt építjük fel a karcsúsított adatstruktúrát
    tiszta_adatbazis = []

    for station in eredeti_adatok:
        uj_megallo = {
            "id": station.get("id"),
            "hu": station.get("hu"),
            "ro": station.get("ro"),
            "lines": []
        }

        for line in station.get("lines", []):
            uj_vonal = {
                "num": line.get("num"),
                "dest": line.get("dest"),
                "orare": []
            }

            for ora_csoport in line.get("orare", []):
                uj_ora_csoport = {
                    "title": ora_csoport.get("title"),
                    "rows": []
                }

                for row in ora_csoport.get("rows", []):
                    # Csak az óra (h) és a percek (m) listája marad meg, a felesleges kulcsok nélkül
                    tisztitott_percek = [entry.get("m") for entry in row.get("entries", [])]
                    
                    uj_sor = {
                        "h": row.get("h"),
                        "m": tisztitott_percek
                    }
                    uj_ora_csoport["rows"].append(uj_sor)

                uj_vonal["orare"].append(uj_ora_csoport)
            uj_megallo["lines"].append(uj_vonal)

        tiszta_adatbazis.append(uj_megallo)

    # Mentés a karcsúsított JSON fájlba
    kimeneti_fajl = "multitrans_tiszta.json"
    with open(kimeneti_fajl, "w", encoding="utf-8") as f:
        json.dump(tiszta_adatbazis, f, ensure_ascii=False, indent=2)
        
    print(f"KÉSZ! A karcsúsított adatbázis mentve ide: '{kimeneti_fajl}'")
    print(f"Összesen feldolgozott megállók száma: {len(tiszta_adatbazis)}")

else:
    print("Nem sikerült kinyerni a STATIONS tömböt.")