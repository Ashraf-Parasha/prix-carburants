# Où le carburant est-il le moins cher en France ?

**Carte interactive des prix à la pompe dans 9 261 stations-service, et ce qui explique les écarts entre départements.**
Science des données descriptive · données ouvertes · cartographie web · Python, pandas, GeoPandas, Leaflet

[![Aperçu de la carte interactive](docs/apercu_carte.png)](https://ashraf-parasha.github.io/prix-carburants/carte_prix_carburants.html)

🗺️ [Ouvrir la carte interactive](https://ashraf-parasha.github.io/prix-carburants/carte_prix_carburants.html) · 📄 [Rapport PDF (7 pages)](rapport/rapport.pdf) · 🇬🇧 [Version anglaise de ce projet](https://github.com/Ashraf-Parasha/fuel-prices-france)

## Problématique

Le prix d'un litre de gazole varie de plus de 20 centimes d'une station à l'autre. **Où faire le plein
au meilleur prix, et qu'est-ce qui explique ces écarts : la région, le type de station, la concurrence ?**

## Réponse en une ligne

Le Finistère est le département le moins cher (gazole 1,992 €), Paris le plus cher (2,226 €), soit
**11,72 € d'écart sur un plein de 50 L**. Le type de station pèse autant que la géographie : à département
égal, une grande surface est 3,5 c€/L moins chère que la moyenne locale, une station d'autoroute 14 c€/L
plus chère, et plus un département compte de grandes surfaces, moins il est cher (r = −0,80).

## Données et sources

Relevé officiel du **1er décembre 2026**, 9 261 stations de France métropolitaine.

- **Prix** : flux quotidien officiel de prix-carburants.gouv.fr (ministère de l'Économie, licence ouverte),
  récupéré via le miroir public [jlicois/plein-moins-cher-data](https://github.com/jlicois/plein-moins-cher-data),
  qui fournit les 29 relevés du 3 novembre au 1er décembre 2026.
- **Coordonnées, adresses et enseignes** : miroir public [Lingelo/fuel-radar](https://github.com/Lingelo/fuel-radar),
  joint par l'identifiant officiel de la station.
- **Contours des départements** : [gregoiredavid/france-geojson](https://github.com/gregoiredavid/france-geojson).
- **Leaflet 1.9.4** (BSD-2, `vendor/`), fond de carte © Esri, © OpenStreetMap, police Inter (SIL OFL 1.1, `charte/`).

Le [fichier officiel du 1er décembre](https://donnees.roulez-eco.fr/opendata/jour/20261201) donne 9 633 stations avec un prix. Les 31 934 prix retenus après jointure et nettoyage concordent avec ce fichier. En utilisant les codes postaux pour inclure les 372 stations écartées, on obtient 11,53 € d’écart sur 50 litres de gazole entre Paris et le Finistère, contre 11,72 € dans la sélection cartographiée.

## Méthode

1. **Nettoyage et jointure** des prix et des stations, contrôle des valeurs aberrantes, classement des
   stations en quatre familles (grande surface, réseau pétrolier, indépendante, autoroute).
2. **Moyennes** par département, région et famille, pour les six carburants (gazole, E10, SP95, SP98, E85, GPLc).
3. **Effet du type de station à département égal** : écart de chaque station à la moyenne de son département.
4. **Carte interactive autonome** : un seul fichier HTML, carte des stations ou des départements, choix du
   carburant et des familles, classement recalculé à la volée, recherche de commune, fiche détaillée au clic, affichage mobile.

## Résultats

| | Gazole | E10 |
|---|---|---|
| Moyenne nationale | 2,052 € | 1,914 € |
| Département le moins cher | Finistère, 1,992 € | Finistère, 1,860 € |
| Département le plus cher | Paris, 2,226 € | Paris, 1,982 € |
| Écart sur un plein de 50 L | **11,72 €** | 6,06 € |
| Grande surface / autoroute | 2,011 € / 2,194 € | 1,893 € / 2,050 € |

Le relevé couvre 9 261 stations, dont 9 148 indiquent un prix pour le gazole. Les écarts pour 50 L sont calculés avant d’arrondir les moyennes départementales affichées à trois décimales.

![Prix moyen du gazole par département](figures/carte_departements.png)

## Limites

- Couverture inégale des carburants : gazole 99 % des stations, E10 79 %, SP98 80 %, E85 41 %, SP95 29 %, GPLc 16 %.
- Moyennes non pondérées par les volumes vendus (non publiés) : prix affiché, pas prix payé.
- Un seul jour, dans un mois où le gazole a baissé de 21 c€/L.
- Familles reconstruites : enseigne absente pour 667 stations, autoroute repérée par l'adresse.
- Outre-mer absent ; 372 stations sans correspondance dans le fichier géographique (4 % du parc).

## Reproduire

```bash
pip install -r requirements.txt
python telecharger.py      # données -> donnees/stations.csv, donnees/historique_national.csv
python prix_carburants.py  # moyennes -> results.json, tables/, figures/, rapport/donnees/
python carte.py            # carte -> carte_prix_carburants.html
cd rapport && pdflatex rapport.tex && pdflatex rapport.tex
```

La carte s'ouvre aussi en local : télécharger `carte_prix_carburants.html` et l'ouvrir dans un navigateur.

## Structure du dépôt

| Fichier | Rôle |
|---|---|
| `telecharger.py` | Téléchargement des prix et des stations |
| `prix_carburants.py` | Nettoyage, moyennes, tables et figures |
| `carte.py`, `carte_modele.html` | Génération de la carte interactive à partir du modèle HTML |
| `carte_prix_carburants.html` | La carte, autonome (un seul fichier) |
| `charte/`, `vendor/` | Charte graphique commune (CSS, JS, police) et Leaflet |
| `donnees/`, `tables/` | Données préparées et résultats agrégés |
| `rapport/` | Rapport de 7 pages et sa source LaTeX |

---

Bilal Ashraf · Master en Ingénierie Mathématique, Université Côte d'Azur
