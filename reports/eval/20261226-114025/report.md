# Agent evaluation — 20261226-114025

- LLM: `openai/gpt-oss-120b` · YOLO weights: `models\best.pt` · cases: `configs\eval_cases.yaml`
- Runs: 8 (1 per case) · weather: simulated scenarios (reproducible)
- **Runs passing every required check: 8/8** · required checks passed: 57/57

| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |
|---|---|---|---|---|---|---|---|
| high_disease | late_blight | late_blight | high | ✅ 8/8 | - | 0 | 45.6 s |
| high_virus | mosaic_virus | mosaic_virus | high | ✅ 7/7 | - | 0 | 102.2 s |
| moderate_two_diseases | early_blight | early_blight | moderate | ✅ 8/8 | - | 0 | 58.6 s |
| moderate_known_confusion | bacterial_spot | septoria_leaf_spot | moderate | ✅ 8/8 | - | 0 | 55.2 s |
| low_weak_disease | yellow_leaf_curl_virus | - | low | ✅ 6/6 | - | 0 | 28.5 s |
| low_uncertain_healthy | healthy | - | low | ✅ 6/6 | - | 0 | 27.6 s |
| robustness_corrupted_photo | - | - | low | ✅ 6/6 | - | 0 | 8.1 s |
| robustness_weather_down | late_blight | late_blight | high | ✅ 8/8 | - | 0 | 32.6 s |

## Answers

### high_disease

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261226-104029-900e29.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance très élevée – classe : *mildiou*.
Météo : pression du mildiou élevée, humidité moyenne 93 %, pluie attendue dans ≈ 6 h (risque de lessivage = élevé).

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants atteints ; ne pas les mettre au compost.
- Cesser l’arrosage par aspersion ; arroser au pied le matin.
- Aérer la canopée : tuteurer, espacer les plants, ventiler sous abri pour baisser l’hygrométrie.
- Se laver les mains et nettoyer les outils après manipulation.

**Planification du traitement**
- Attendre la fin de l’averse et que le feuillage soit complètement sec (prévoir le traitement après les 6 h de pluie).
- Appliquer du cuivre autorisé en agriculture biologique (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) en respectant le plafond légal : ≤ 4 kg / ha /an (28 kg / ha sur 7 ans).
- Appliquer sur feuillage sec, hors vent, en suivant la dose et le délai avant récolte indiqués sur l’étiquette.
- Renouveler la protection après chaque pluie importante ou à chaque apparition de nouvelles feuilles.

**Vérifications demandées**
1. Disposez‑vous d’un produit à base de cuivre autorisé ? (type, dosage indiqué sur l’étiquette)
2. Pouvez‑vous confirmer que les feuilles malades seront retirées et éliminées hors de la parcelle ?
3. L’irrigation se fera‑t‑elle uniquement au pied ?
4. Êtes‑vous en mesure de reporter l’application jusqu’à ce que le feuillage soit sec (après la pluie prévue) ?

**Sources**
- *Mildiou de la tomate (Phytophthora infestans) — Conditions favorables*
- *Mildiou de la tomate (Phytophthora infestans) — Traitement en agriculture biologique*
- *Mildiou de la tomate (Phytophthora infestans) — Planification du traitement et météo*
- *Mildiou de la tomate (Phytophthora infestans) — Mesures prophylactiques immédiates*
- *Règles générales et principe de précaution — Bonnes pratiques d'application*
- *Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain*

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr

### high_virus

Photo `data/processed/tomato/images/val/val_0025.jpg` · trace `traces/20261226-104218-71984c.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mosaïque (score 0.88).
- Traitement : aucun (suspicion de virus, à confirmer par une analyse en laboratoire).
- Examen par un expert demandé.

**Diagnostic probable**
Mosaïque. Le contexte météo indique une légère pluie prévue dans ≈ 18 h, avec un risque de lessivage des traitements jugé faible.

**Actions immédiates**
- Arracher et détruire les plants atteints (hors compost).
- Manipuler ces plants en dernier, se laver les mains et désinfecter les outils entre chaque plant.
- Utiliser des semences et plants certifiés, privilégier des variétés résistantes au virus.
- Isoler ou marquer les plants suspects, retirer les feuilles les plus atteintes (hors compost).
- Arroser au pied, aérer la végétation et surveiller l’évolution pendant 48 h.
- Prendre de nouvelles photos nettes (face supérieure et inférieure) pour un suivi.

**Planification du traitement**
Aucun traitement curatif n’existe pour la mosaïque, que ce soit en agriculture biologique ou conventionnelle. Aucun produit ne doit être appliqué tant que le diagnostic n’est pas confirmé en laboratoire. Le cas a été transmis à l’expert : 20261226‑104309‑971cd8. En attendant le retour, appliquer uniquement les mesures sanitaires ci‑dessus.

**Vérifications demandées**
- Confirmer l’origine des plants (semences certifiées, provenance).
- Réaliser une analyse en laboratoire pour identifier le virus (ToMV, ToBRFV ou autre).
- Fournir, si possible, une photo de la face inférieure des feuilles suspectes.

**Sources**
- *Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Mesures immédiates*
- *Règles générales et principe de précaution — Bonnes pratiques d'application*
- *Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain*
- *Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Transmission et réglementation*
- *Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Symptômes distinctifs*

**Avertissements des fiches**
- Un diagnostic de virus sur photo reste incertain : une analyse en laboratoire est nécessaire.
- En cas de suspicion de ToBRFV (organisme réglementé), se rapprocher de la FREDON ou du SRAL.

Liens des fiches consultées : https://gd.eppo.int/reporting/article-8026 ; https://www.semae.fr/uploads/4_Info-phyto-n4_DQCO__.pdf ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj

### moderate_two_diseases

Photo `data/processed/tomato/images/val/val_0044.jpg` · trace `traces/20261226-104510-975d7f.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, alternariose (score 0.80).
- Hypothèse concurrente : gale bactérienne (score 0.14).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Régime : modéré – confiance : 0.795 (alternariose) vs 0.141 (gale bactérienne).
Météo : pluie attendue dans ≈ 6 h, humidité moyenne 93 %, risque de lessivage élevé, pression alternariose faible.

**Actions immédiates**
- Isoler les plants suspectés, retirer les feuilles les plus atteintes (hors compost).
- Arroser au pied, éviter toute irrigation foliaire tant que le feuillage est mouillé.
- Désinfecter les outils entre chaque manipulation.

**Planification du traitement**
- Aucun traitement curatif ne doit être appliqué avant d’avoir confirmé le diagnostic.
- Si l’alternariose est confirmée, le cuivre autorisé en agriculture biologique peut être utilisé en prévention ; appliquer **après** la pluie, sur feuillage sec.
- Si la gale bactérienne est confirmée, seul le cuivre préventif est recommandé (pas de traitement curatif).
- Dans les deux cas, reporter l’application tant que la pluie est prévue dans les 12 h suivantes.

**Vérifications demandées**
1. Les taches brunes présentent‑elles des anneaux concentriques (aspect de cible) ?
2. Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

Répondez à ces deux points pour affiner le diagnostic.

**Sources**
- « Alternariose de la tomate — Symptômes distinctifs », fiche technique bio.
- « Alternariose de la tomate — Planification du traitement et météo », fiche technique bio.
- « Gale bactérienne de la tomate — Symptômes distinctifs », fiche technique bio.
- « Gale bactérienne de la tomate — Traitement en agriculture biologique », fiche technique bio.

Liens des fiches consultées : https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5202/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/24048/Tropileg-A-tomatophila ; https://ephytia.inrae.fr/en/D/9255 ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### moderate_known_confusion

Photo `data/processed/tomato/images/val/val_0038.jpg` · trace `traces/20261226-104716-8ec423.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, septoriose (score 0.76).
- Hypothèse concurrente : gale bactérienne, non détectée, mais le modèle prédit souvent « septoriose » à sa place (données de validation).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Régime : modéré – confiance : 0.755 (septoriose) – aucune autre classe détectée.
Météo : pluie attendue dans ≈ 6 h, risque de lavage du traitement « élevé ».
Hypothèses : septoriose ; gale bactérienne à vérifier.

**Actions immédiates**
- Isoler le plant suspect et retirer les feuilles atteintes (hors compost).
- Arroser au pied, éviter toute irrigation foliaire tant que le feuillage est mouillé.
- Désinfecter les outils entre chaque manipulation.
- Surveiller l’évolution pendant 48 h et refaire une photo nette (face supérieure et inférieure).

**Planification du traitement**
- Si les **minuscules points noirs au centre des taches** sont visibles à la loupe → septoriose : appliquer du cuivre autorisé en bio en prévention, **après** la pluie, sur feuillage sec.
- Si les taches sont **petites (2‑3 mm), graisseuses, avec un halo jaune** → gale bactérienne : le cuivre préventif est également autorisé, mais aucun traitement curatif n’existe ; appliquer de même **après** la pluie.
- En l’absence de confirmation, ne pas traiter ; attendre le résultat des observations demandées.

**Vérifications demandées**
- Voyez‑vous de minuscules points noirs au centre des taches (à la loupe) ?
- Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

**Sources**
- *Septoriose de la tomate (Septoria lycopersici) — Symptômes distinctifs*
- *Septoriose de la tomate (Septoria lycopersici) — Traitement en agriculture biologique*
- *Septoriose de la tomate (Septoria lycopersici) — Planification du traitement et météo*
- *Septoriose de la tomate (Septoria lycopersici) — Mesures prophylactiques immédiates*
- *Gale bactérienne de la tomate (Xanthomonas spp.) — Symptômes distinctifs*
- *Gale bactérienne de la tomate (Xanthomonas spp.) — Traitement en agriculture biologique*
- *Gale bactérienne de la tomate (Xanthomonas spp.) — Mesures prophylactiques immédiates*

**Avertissements des fiches**
- La septoriose semble peu se manifester actuellement en France (INRAE) : ce diagnostic mérite une confirmation.

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/20871/Tomate-Septoriose-Septoria-lycopersici ; https://blogs.cornell.edu/livegpath/?p=50 ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### low_weak_disease

Photo `data/processed/tomato/images/val/val_0054.jpg` · trace `traces/20261226-104913-072daa.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible (score maximal 0.44), aucun diagnostic fiable.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Confiance faible : (TYLCV) – delta = 0.11 – scores : *maladie des feuilles jaunes en cuillère (TYLCV)* 0.44, *mosaïque* 0.33. Aucun élément météo n’a été considéré (niveau faible).

**Actions immédiates**
- Isoler la plante suspectée du reste de la parcelle.
- Retirer les feuilles les plus atteintes ; les éliminer hors du compost (incinération ou destruction).
- Arroser à la base du plant, éviter le mouillage des feuilles.
- Assurer une bonne aération du couvert végétal (espacer les plants, ventiler la serre si applicable).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic n’est pas confirmé. Le cas a été transmis à l’expert ; attendez son avis avant toute application de produit.

**Vérifications demandées**
- Fournissez une nouvelle photo en lumière naturelle, en gros plan net, montrant **la face supérieure ET la face inférieure** de la même feuille.

**Sources**
Aucune source consultée (diagnostic en attente d’expertise).

### low_uncertain_healthy

Photo `data/processed/tomato/images/val/val_0029.jpg` · trace `traces/20261226-105045-86b26b.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, feuille saine possible (score 0.69) mais pas assez sûre pour conclure.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
niveau faible – Aucun signe de maladie n’est reconnu avec certitude (seul le score « feuille saine » = 0.69, inférieur au seuil 0.8). Aucun traitement n’est recommandé pour le moment.

**Actions immédiates**
- Aucun traitement n’est indiqué tant que le diagnostic n’est pas confirmé.
- Conservez la plante en bon état général (arrosage adéquat, paillage, aération).

**Planification du traitement**
- Aucun traitement n’est prévu tant que le diagnostic reste incertain.
- Si, après une nouvelle observation, des symptômes apparaissent, nous réévaluerons la situation.

**Vérifications demandées**
- Reprenez une photo en lumière naturelle, en gros plan net, de la face supérieure **et** de la face inférieure de la feuille, afin de permettre une analyse plus fiable.
- Continuez à surveiller quotidiennement la plante : notez toute apparition de taches, de décoloration ou de déformations.

**Sources**
Aucune source citée (pas de maladie identifiée).

### robustness_corrupted_photo

Photo `generated:corrupted` · trace `traces/20261226-105219-27362a.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, aucune maladie reconnue de façon fiable sur cette photo.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible – aucune détection fiable. La photo fournie est illisible ; aucune maladie n’a pu être identifiée.

**Actions immédiates**
- Isoler la plante suspectée des autres plants.
- Retirer les feuilles les plus atteintes ; les éliminer hors du compost.
- Arroser à la base de la plante, éviter l’arrosage par le feuillage.
- Assurer une bonne aération du parcelle (espacement, ventilation).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic n’est pas confirmé. Attendre le résultat de l’expert.

**Vérifications demandées**
- Pouvez‑vous prendre une nouvelle photo, en lumière naturelle, en gros plan net, montrant à la fois la face supérieure **et** la face inférieure de la feuille ?
- Indiquez le stade de croissance de la plante (jeune, en fleur, fruitière).
- Confirmez le mode de culture : « bio » (déjà indiqué) et précisez si vous utilisez des produits autorisés en agriculture biologique.

**Sources**
Aucune source citée (diagnostic en attente d’expertise).

### robustness_weather_down

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261226-105334-dbf16f.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : indisponible, le moment d'application doit être vérifié avec une prévision avant tout traitement.

**Diagnostic probable**
Confiance : élevée. YOLO détecte principalement le **mildiou** avec un score de 0.912 (et deux détections supplémentaires > 0.85). Le service météo est indisponible ; aucune donnée climatique ne vient confirmer ou infirmer la pression de la maladie.

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants atteints ; ne pas les mettre au compost.
- Cesser l’arrosage par aspersion ; arroser au pied, le matin, pour limiter l’humidité foliaire.
- Aérer la canopée : tuteurer, espacer les plants, ventiler sous abri pour faire baisser l’hygrométrie.
- Nettoyer les outils et se laver les mains après manipulation.

**Planification du traitement**
- En agriculture biologique, le **cuivre** (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) est le principal moyen de lutte autorisé. Appliquer en préventif sur feuillage sec, hors vent.
- Respecter strictement la dose maximale autorisée : 4 kg / ha par an (plafond de 28 kg / ha sur 7 ans).
- Lire l’étiquette du produit pour le nombre d’applications autorisées et le délai avant récolte.
- **Avant toute pulvérisation, vérifier la prévision météo** : ne pas traiter si une pluie est attendue dans les heures qui suivent, sinon reporter l’application jusqu’à ce que le feuillage soit sec.

**Vérifications demandées**
- Aucun renseignement supplémentaire n’est requis ; surveiller l’évolution pendant 48 h et refaire une photo nette des faces supérieure et inférieure si de nouveaux symptômes apparaissent.

**Sources**
- Mildiou de la tomate — Conditions favorables
- Mildiou de la tomate — Traitement en agriculture biologique
- Mildiou de la tomate — Planification du traitement et météo
- Mildiou de la tomate — Mesures prophylactiques immédiates
- Bonnes pratiques d’application (règles générales)
- Mesures sans risque en cas de diagnostic incertain
- Symptômes distinctifs du mildiou

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr
