"""Étape 2 : nettoyer, classer les stations, calculer les moyennes et produire les figures.

Lancer d'abord telecharger.py. Sorties : results.json, tables/*.csv, rapport/donnees/*.dat,
figures/carte_departements.pdf/.png.
"""
import json
import os
import re

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

CARBURANTS = ["Gazole", "E10", "SP95", "SP98", "E85", "GPLc"]
PRINCIPAUX = ["Gazole", "E10"]          # les deux carburants les plus vendus
BORNES = {"E85": (0.5, 1.5), "GPLc": (0.6, 1.6)}  # autres carburants : 1,5 à 3 €/L
PLEIN = 50                              # litres

REGIONS = {
    "Auvergne-Rhône-Alpes": "01 03 07 15 26 38 42 43 63 69 73 74",
    "Bourgogne-Franche-Comté": "21 25 39 58 70 71 89 90",
    "Bretagne": "22 29 35 56",
    "Centre-Val de Loire": "18 28 36 37 41 45",
    "Corse": "2A 2B",
    "Grand Est": "08 10 51 52 54 55 57 67 68 88",
    "Hauts-de-France": "02 59 60 62 80",
    "Île-de-France": "75 77 78 91 92 93 94 95",
    "Normandie": "14 27 50 61 76",
    "Nouvelle-Aquitaine": "16 17 19 23 24 33 40 47 64 79 86 87",
    "Occitanie": "09 11 12 30 31 32 34 46 48 65 66 81 82",
    "Pays de la Loire": "44 49 53 72 85",
    "Provence-Alpes-Côte d'Azur": "04 05 06 13 83 84",
}
REGION_DE = {d: r for r, ds in REGIONS.items() for d in ds.split()}

GMS = r"intermarch|carrefour|leclerc|\bu\b|auchan|netto|mousquetaires|roady|cora|casino|g[ée]ant|match|" \
      r"spar|atac|leader price|monoprix|simply|8 [àa] huit|utile|bi1|colruyt|shopi|aldi|lidl|g20|proxi"
PETROLIER = r"total|esso|bp|shell|eni|agip|avia|dyneff|[eé]lan|gulf"
FICHIER = {"Grande surface": "gms", "Réseau pétrolier": "petrolier", "Indépendante": "independante",
           "Autoroute": "autoroute"}
AUTOROUTE = r"autoroute|\baut\b|\bA\s?\d{1,3}\b|^aire d"


def type_station(s):
    """Quatre familles, dans cet ordre de priorité : l'autoroute l'emporte sur l'enseigne."""
    if re.search(AUTOROUTE, s.adresse, re.I):
        return "Autoroute"
    if re.search(GMS, s.enseigne, re.I):
        return "Grande surface"
    if re.search(PETROLIER, s.enseigne, re.I):
        return "Réseau pétrolier"
    return "Indépendante"


def charger():
    df = pd.read_csv("donnees/stations.csv", dtype={"dep": str, "cp": str})
    df[["adresse", "enseigne"]] = df[["adresse", "enseigne"]].fillna("")
    for c in CARBURANTS:
        lo, hi = BORNES.get(c, (1.5, 3.0))
        df.loc[~df[c].between(lo, hi), c] = None      # prix aberrants (saisie à 1,169 €, 2,9 € l'E85...)
    df = df[df[CARBURANTS].notna().any(axis=1)].copy()
    df["region"] = df.dep.map(REGION_DE)
    df["type"] = df.apply(type_station, axis=1)
    return df


def moyennes(df, cle):
    t = df.groupby(cle)[PRINCIPAUX].agg(["mean", "count"])
    t.columns = [f"{c}_{s}" for c, s in t.columns]
    return t.round(4)


def main():
    os.makedirs("tables", exist_ok=True)
    os.makedirs("rapport/donnees", exist_ok=True)
    os.makedirs("figures", exist_ok=True)
    df = charger()
    n = len(df)
    hist = pd.read_csv("donnees/historique_national.csv", parse_dates=["date"])

    nat = {c: dict(moyenne=round(df[c].mean(), 4), mediane=round(df[c].median(), 4),
                   ecart_type=round(df[c].std(), 4), n=int(df[c].notna().sum()),
                   couverture=round(df[c].notna().mean(), 4)) for c in CARBURANTS}
    dep, reg, typ = moyennes(df, "dep"), moyennes(df, "region"), moyennes(df, "type")
    noms = gpd.read_file("donnees/departements.geojson").set_index("code")["nom"]
    dep.insert(0, "nom", noms.reindex(dep.index))
    dep.insert(1, "part_gms", df.groupby("dep").type.apply(lambda t: (t == "Grande surface").mean()).round(3))
    for t, nom in [(dep, "departements"), (reg, "regions"), (typ, "types")]:
        t.to_csv(f"tables/moyennes_{nom}.csv")

    # Écart par famille « à département égal » : on compare chaque famille à la moyenne
    # de son propre département, puis on moyenne ces écarts sur la France.
    for c in PRINCIPAUX:
        df[f"ecart_{c}"] = df[c] - df.groupby("dep")[c].transform("mean")
    ecart_type = df.groupby("type")[[f"ecart_{c}" for c in PRINCIPAUX]].mean().round(4)

    hist = hist.sort_values("date")
    assert hist.date.is_unique and not hist.empty
    res = dict(jours_observes=len(hist), date_debut=str(hist.date.min().date()),
               date_releve=str(hist.date.max().date()), stations=n,
               stations_par_type=df.type.value_counts().to_dict(), national=nat,
               ecart_type_meme_departement=ecart_type.to_dict())
    for c in PRINCIPAUX:
        d = dep[dep[f"{c}_count"] >= 20].sort_values(f"{c}_mean")
        r = reg.dropna(subset=[f"{c}_mean"]).sort_values(f"{c}_mean")
        res[c] = dict(
            dep_moins_cher=[d.index[0], d.nom.iloc[0], d[f"{c}_mean"].iloc[0]],
            dep_plus_cher=[d.index[-1], d.nom.iloc[-1], d[f"{c}_mean"].iloc[-1]],
            ecart_dep=round(d[f"{c}_mean"].iloc[-1] - d[f"{c}_mean"].iloc[0], 4),
            ecart_dep_plein=round(PLEIN * (d[f"{c}_mean"].iloc[-1] - d[f"{c}_mean"].iloc[0]), 2),
            top5=list(zip(d.index[:5], d.nom[:5], d[f"{c}_mean"][:5])),
            flop5=list(zip(d.index[-5:], d.nom[-5:], d[f"{c}_mean"][-5:])),
            region_moins_chere=[r.index[0], r[f"{c}_mean"].iloc[0]],
            region_plus_chere=[r.index[-1], r[f"{c}_mean"].iloc[-1]],
            types=typ[f"{c}_mean"].to_dict(),
            station_min=df.loc[df[c].idxmin(), ["enseigne", "ville", "dep", c]].tolist(),
            station_max=df.loc[df[c].idxmax(), ["enseigne", "ville", "dep", c]].tolist(),
            evolution_periode=round(hist[c].iloc[-1] - hist[c].iloc[0], 4),
        )

    # Fichiers .dat pour pgfplots
    hist.assign(jour=range(len(hist)))[["jour"] + PRINCIPAUX].to_csv(
        "rapport/donnees/historique.dat", sep=" ", index=False)
    reg.sort_values("Gazole_mean").reset_index().assign(i=lambda x: range(len(x)))[
        ["i", "region", "Gazole_mean", "E10_mean"]].to_csv(
        "rapport/donnees/regions.dat", sep="\t", index=False, na_rep="nan")
    for t in typ.index:  # histogrammes des prix du gazole par famille
        h = pd.cut(df.loc[df.type == t, "Gazole"], bins=[1.85 + 0.02 * k for k in range(36)])
        f = h.value_counts(normalize=True, sort=False)
        pd.DataFrame({"x": [i.left for i in f.index], "y": f.values}).to_csv(
            f"rapport/donnees/hist_{FICHIER[t]}.dat", sep=" ", index=False)
    dep[dep.Gazole_count >= 20].reset_index()[["dep", "part_gms", "Gazole_mean"]].to_csv(
        "rapport/donnees/gms_prix.dat", sep=" ", index=False)
    res["correlation_gms_gazole"] = round(dep.loc[dep.Gazole_count >= 20, ["part_gms", "Gazole_mean"]].corr().iloc[0, 1], 3)
    pd.DataFrame({"carburant": CARBURANTS, "part": [100 * nat[c]["couverture"] for c in CARBURANTS]}
                 ).to_csv("rapport/donnees/couverture.dat", sep=" ", index=False)

    json.dump(res, open("results.json", "w"), ensure_ascii=False, indent=1, default=str)

    # Carte des départements (couleur autorisée dans les figures)
    geo = gpd.read_file("donnees/departements.geojson").merge(dep, left_on="code", right_index=True)
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.2))
    for ax, c in zip(axes, PRINCIPAUX):
        geo.plot(column=f"{c}_mean", cmap="RdYlGn_r", linewidth=0.3, edgecolor="white", ax=ax,
                 legend=True, legend_kwds=dict(shrink=0.6, label="€ par litre", format="%.2f"),
                 missing_kwds=dict(color="#dddddd", label="pas de prix"))
        ax.set_title(f"{c} : prix moyen par département", fontsize=11)
        ax.set_axis_off()
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(f"figures/carte_departements.{ext}", dpi=200, bbox_inches="tight")

    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
