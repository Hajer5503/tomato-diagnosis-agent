# Agent evaluation — 20261225-162815

- LLM: `openai/gpt-oss-120b` · YOLO weights: `models\best.pt` · cases: `configs\eval_cases.yaml`
- Runs: 3 (1 per case) · weather: simulated scenarios (reproducible)
- **Runs passing every required check: 3/3** · required checks passed: 21/21

| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |
|---|---|---|---|---|---|---|---|
| high_virus | mosaic_virus | mosaic_virus | high | ✅ 7/7 | - | 0 | 13.0 s |
| moderate_known_confusion | bacterial_spot | septoria_leaf_spot | moderate | ✅ 8/8 | - | 0 | 15.4 s |
| low_uncertain_healthy | healthy | - | low | ✅ 6/6 | - | 0 | 10.0 s |

## Answers

### high_virus

Photo `data/processed/tomato/images/val/val_0025.jpg` · trace `traces/20261225-152817-161662.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mosaïque (score 0.88).
- Traitement : aucun (suspicion de virus, à confirmer par une analyse en laboratoire).
- Examen par un expert demandé.

**Diagnostic probable** – Confiance : haute. Classe : mosaïque – Le contexte météo indique une légère pluie prévue dans ≈ 18 h (risque de lessivage faible), mais aucune donnée ne rend la météo décisive pour ce virus.

**Actions immédiates**
- Aucun traitement curatif n’existe.
- Arracher et détruire les plants atteints (hors compost).
- Se laver les mains et désinfecter les outils entre chaque plant.
- Isoler ou marquer le plant suspect, retirer les feuilles les plus atteintes (hors compost), arroser au pied, aérer la végétation et surveiller l’évolution pendant 48 h.

**Planification du traitement**
- Aucun produit phytosanitaire n’est recommandé ; la seule option est la prévention et la gestion sanitaire.
- Faire analyser les tissus suspects en laboratoire pour confirmer la présence du virus (ToMV, ToBRFV ou autre).
- En cas de suspicion de ToBRFV, contacter la FREDON ou le service régional de l’alimentation (SRAL) conformément à la réglementation.

**Vérifications demandées**
- Fournir des semences et plants certifiés, de préférence des variétés résistantes au virus.
- Confirmer l’origine des plants et des semences (certification).
- Réaliser une analyse en laboratoire (PCR ou ELISA) sur les tissus prélevés.

**Sources**
- « Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Mesures immédiates »
- « Règles générales et principe de précaution — Bonnes pratiques d’application »
- « Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain »
- « Mosaïque de la tomate — Transmission et réglementation »
- « Mosaïque de la tomate — Symptômes distinctifs »

**Avertissements des fiches**
- Un diagnostic de virus sur photo reste incertain : une analyse en laboratoire est nécessaire.
- En cas de suspicion de ToBRFV (organisme réglementé), se rapprocher de la FREDON ou du SRAL.

Liens des fiches consultées : https://gd.eppo.int/reporting/article-8026 ; https://www.semae.fr/uploads/4_Info-phyto-n4_DQCO__.pdf ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj

### moderate_known_confusion

Photo `data/processed/tomato/images/val/val_0038.jpg` · trace `traces/20261225-152935-f86dd8.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, septoriose (score 0.76).
- Hypothèse concurrente : gale bactérienne, non détectée, mais le modèle prédit souvent « septoriose » à sa place (données de validation).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance modérée. YOLO détecte **septoriose** (confidence = 0.755). Le temps est très humide (humidité moyenne = 93 %) et une pluie importante est attendue dans ≈ 6 h (risque de lavage = élevé). Ces conditions favorisent à la fois la septoriose et la gale bactérienne, d’où la nécessité de vérifier les symptômes distinctifs.

**Actions immédiates**
- Isoler le plant suspect et retirer les feuilles atteintes (hors compost).
- Arroser au pied, éviter toute irrigation par aspersion.
- Aérer la canopée et ne pas travailler sur le feuillage mouillé.
- Désinfecter les outils entre chaque manipulation.

**Planification du traitement** (conditionnel)
- Si la **septoriose** est confirmée : appliquer du cuivre autorisé en agriculture biologique en prévention, **après** la pluie et sur feuillage sec, puis renouveler si une nouvelle pluie survient.
- Si la **gale bactérienne** est confirmée : aucun traitement curatif disponible ; le cuivre peut être utilisé en prévention, également **après** la pluie.

**Vérifications demandées**
- Voyez‑vous de minuscules points noirs au centre des taches (à la loupe) ?
- Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

**Sources**
- *Septoriose de la tomate (Septoria lycopersici) — Symptômes distinctifs*
- *Gale bactérienne de la tomate (Xanthomonas spp.) — Symptômes distinctifs*

**Avertissements des fiches**
- La septoriose semble peu se manifester actuellement en France (INRAE) : ce diagnostic mérite une confirmation.

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/20871/Tomate-Septoriose-Septoria-lycopersici ; https://blogs.cornell.edu/livegpath/?p=50 ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### low_uncertain_healthy

Photo `data/processed/tomato/images/val/val_0029.jpg` · trace `traces/20261225-153055-b77c09.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, feuille saine possible (score 0.69) mais pas assez sûre pour conclure.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Résumé** : confiance maximale = 0.69 (feuille saine), aucune autre classe détectée, aucune donnée météo prise en compte.

**Diagnostic probable**
Régime : faible. Le modèle YOLO n’a détecté aucune maladie avec un score suffisant. Le partage de feuilles malades visible est 0 %. Aucun diagnostic fiable ne peut être posé à partir de cette image.

**Actions immédiates**
- Aucun traitement n’est recommandé pour le moment.
- Le cas a été transmis à la file de révision d’expert (référence : 20261225‑153101‑93bd59).

**Planification du traitement**
- Aucun traitement n’est conseillé tant que le diagnostic n’est pas confirmé par un expert.

**Vérifications demandées**
- Reprenez une photo en lumière naturelle, en gros plan net, de la face supérieure **et** de la face inférieure de la feuille concernée.
- Veillez à ce que la feuille soit bien visible et que les deux faces soient clairement exposées.

**Sources**
*(Aucune source citée, aucune maladie identifiée.)*
