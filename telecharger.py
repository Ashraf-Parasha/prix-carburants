"""Étape 1 : récupérer les données et construire un tableau propre, une ligne par station.

Source officielle : flux quotidien des prix des carburants (prix-carburants.gouv.fr,
publié sur data.gouv.fr). L'environnement de travail n'accède pas directement à
data.gouv.fr ; on passe donc par deux miroirs publics sur GitHub qui republient ce flux :
  - prix : jlicois/plein-moins-cher-data, relevés quotidiens par station ;
  - stations : Lingelo/fuel-radar, coordonnées, adresse et enseigne de chaque station.
Les deux partagent l'identifiant officiel de la station, ce qui permet la jointure.
"""
import datetime as dt
import glob
import json
import os
import urllib.request

import pandas as pd

RAW = "https://raw.githubusercontent.com"
PRIX = RAW + "/jlicois/plein-moins-cher-data/main/data/shards/{:02d}.json"
STATIONS = RAW + "/Lingelo/fuel-radar/main/apps/web/public/data/departments/{}.json"
GEOJSON = RAW + "/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson"
DEPTS = [f"{i:02d}" for i in range(1, 96) if i != 20] + ["2A", "2B"]
CARBURANTS = ["Gazole", "E10", "SP95", "SP98", "E85", "GPLc"]


def telecharger(url, chemin):
    if not os.path.exists(chemin):
        os.makedirs(os.path.dirname(chemin), exist_ok=True)
        urllib.request.urlretrieve(url, chemin)


def main():
    for i in range(64):
        telecharger(PRIX.format(i), f"donnees/brut_prix/{i:02d}.json")
    for d in DEPTS:
        telecharger(STATIONS.format(d), f"donnees/brut_stations/{d}.json")
    telecharger(GEOJSON, "donnees/departements.geojson")

    # Prix : historique {station: {carburant: [[horodatage, prix], ...]}}
    prix = {}
    for f in glob.glob("donnees/brut_prix/*.json"):
        prix.update(json.load(open(f))["stations"])
    jour = max(r[-1][0] for s in prix.values() for r in s.values())  # dernier relevé publié
    print("Dernier relevé :", dt.datetime.fromtimestamp(jour, dt.timezone.utc).date())

    # Série nationale sur la période disponible (moyenne simple des stations, par carburant et par jour)
    serie = [(t, c, p) for s in prix.values() for c, r in s.items() for t, p in r]
    serie = pd.DataFrame(serie, columns=["t", "carburant", "prix"])
    serie = serie[serie.carburant.isin(CARBURANTS) & serie.prix.between(0.3, 4)]
    serie["date"] = pd.to_datetime(serie.t, unit="s").dt.date
    serie.groupby(["date", "carburant"]).prix.mean().unstack().round(4).to_csv(
        "donnees/historique_national.csv")

    # Stations : une ligne par station, une colonne de prix par carburant (relevé du dernier jour)
    lignes = []
    for f in glob.glob("donnees/brut_stations/*.json"):
        for s in json.load(open(f)):
            hist = prix.get(str(s["id"]), {})
            ligne = dict(id=s["id"], lat=s["lat"], lon=s["lng"], adresse=s["addr"],
                         ville=s["city"], cp=s["cp"], dep=os.path.basename(f)[:-5],
                         enseigne=s.get("brand") or "")
            for c in CARBURANTS:
                r = hist.get(c)
                ligne[c] = r[-1][1] if r and r[-1][0] == jour else None
            lignes.append(ligne)
    df = pd.DataFrame(lignes)
    df.to_csv("donnees/stations.csv", index=False)
    print(f"{len(df)} stations géolocalisées, {df[CARBURANTS].notna().any(axis=1).sum()} avec un prix du jour")


if __name__ == "__main__":
    main()
