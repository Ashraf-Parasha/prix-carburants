"""Étape 3 : carte interactive autonome (un seul fichier HTML, Leaflet intégré).

Chaque station est un point coloré selon son prix ; un second calque colore les
départements par prix moyen. Le carburant et les familles de stations se choisissent
dans le panneau. Lancer après prix_carburants.py.
"""
import base64
import json

import pandas as pd

from prix_carburants import CARBURANTS, charger

TYPES = ["Grande surface", "Réseau pétrolier", "Indépendante", "Autoroute"]


def arrondir(coords):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], 3), round(coords[1], 3)]
    return [arrondir(c) for c in coords]


def charte_css():
    """Charte web commune aux cartes, police Inter intégrée en base64 (aucun appel réseau)."""
    police = base64.b64encode(open("charte/inter-latin-wght-normal.woff2", "rb").read()).decode()
    return open("charte/carte-ash.css", encoding="utf-8").read().replace("__INTER_WOFF2__", police)


def main():
    df = charger()
    res = json.load(open("results.json"))
    stations = [[round(s.lat, 4), round(s.lon, 4), TYPES.index(s.type), s.enseigne or "Sans enseigne",
                 s.ville.title(), s.adresse, s.dep] + [None if pd.isna(s[c]) else s[c] for c in CARBURANTS]
                for _, s in df.iterrows()]
    geo = json.load(open("donnees/departements.geojson"))
    for f in geo["features"]:
        f["geometry"]["coordinates"] = arrondir(f["geometry"]["coordinates"])
    page = (open("carte_modele.html", encoding="utf-8").read()
            .replace("__STATIONS__", json.dumps(stations, ensure_ascii=False, separators=(",", ":")))
            .replace("__DEPTS__", json.dumps(geo, ensure_ascii=False, separators=(",", ":")))
            .replace("__CARBURANTS__", json.dumps(CARBURANTS))
            .replace("__TYPES__", json.dumps(TYPES, ensure_ascii=False))
            .replace("__DATE__", res["date_releve"])
            .replace("__CHARTE_CSS__", charte_css())
            .replace("__CHARTE_JS__", open("charte/carte-ash.js", encoding="utf-8").read())
            .replace("__LEAFLET_CSS__", open("vendor/leaflet.css").read())     # Leaflet 1.9.4 intégré :
            .replace("__LEAFLET_JS__", open("vendor/leaflet.js").read()))      # la page marche hors ligne
    open("carte_prix_carburants.html", "w", encoding="utf-8").write(page)
    print(f"carte_prix_carburants.html : {len(stations)} stations, {len(page) / 1e6:.1f} Mo")


if __name__ == "__main__":
    main()
