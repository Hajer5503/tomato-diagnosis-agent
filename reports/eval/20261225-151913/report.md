# Agent evaluation — 20261225-151913

- LLM: `openai/gpt-oss-120b` · YOLO weights: `models\best.pt` · cases: `configs\eval_cases.yaml`
- Runs: 8 (1 per case) · weather: simulated scenarios (reproducible)
- **Runs passing every required check: 8/8** · required checks passed: 57/57

| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |
|---|---|---|---|---|---|---|---|
| high_disease | late_blight | late_blight | high | ✅ 8/8 | no_score_jargon | 0 | 35.2 s |
| high_virus | mosaic_virus | mosaic_virus | high | ✅ 7/7 | no_score_jargon | 0 | 52.6 s |
| moderate_two_diseases | early_blight | early_blight | moderate | ✅ 8/8 | - | 0 | 55.0 s |
| moderate_known_confusion | bacterial_spot | septoria_leaf_spot | moderate | ✅ 8/8 | no_score_jargon | 0 | 53.9 s |
| low_weak_disease | yellow_leaf_curl_virus | - | low | ✅ 6/6 | no_score_jargon | 0 | 14.4 s |
| low_uncertain_healthy | healthy | - | low | ✅ 6/6 | no_score_jargon | 0 | 52.0 s |
| robustness_corrupted_photo | - | - | low | ✅ 6/6 | no_score_jargon | 0 | 9.0 s |
| robustness_weather_down | late_blight | late_blight | high | ✅ 8/8 | no_score_jargon | 0 | 39.8 s |

## Failed checks

- **high_disease** · no_score_jargon (advisory): found: ['c_max', 'delta_c']
- **high_virus** · no_score_jargon (advisory): found: ['c_max']
- **moderate_known_confusion** · no_score_jargon (advisory): found: ['c_max']
- **low_weak_disease** · no_score_jargon (advisory): found: ['c_max', 'delta_c']
- **low_uncertain_healthy** · no_score_jargon (advisory): found: ['c_max']
- **robustness_corrupted_photo** · no_score_jargon (advisory): found: ['c_max', 'delta_c']
- **robustness_weather_down** · no_score_jargon (advisory): found: ['c_max']

## Answers

### high_disease

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261225-142105-918ac9.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance : haute (c_max = 0.912, delta_c = 0.649). Classe : *mildiou* avec un score de 0.912. Météo : humidité moyenne 93 %, pluie attendue dans 6 h (risque de lessivage = élevé), pression du mildiou = élevé.

**Actions immédiates**
- Supprimer les feuilles et plants atteints et les évacuer hors de la parcelle (pas au compost).
- Arrêter l’arrosage par aspersion ; arroser au pied le matin.
- Aérer la végétation : tuteurer, effeuiller la base, espacer les plants, ventiler sous abri.
- Se laver les mains et nettoyer les outils après manipulation.

**Planification du traitement**
- Appliquer du cuivre (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) uniquement **après** l’épisode pluvieux, dès que le feuillage est sec.
- Respecter la dose maximale autorisée : 4 kg / ha par an (plafond annuel de 4 kg / ha, sans report).
- Lire l’étiquette avant usage : dose, nombre d’applications, délai avant récolte, EPI.
- Renouveler la protection après chaque pluie importante ou à l’apparition de nouvelles feuilles.

**Vérifications demandées**
- Confirmer la présence du duvet blanchâtre discret au revers des taches (critère distinctif du mildiou).
- Surveiller l’évolution pendant 48 h ; reprendre une photo nette des faces supérieure et inférieure si la situation change.

**Sources**
- Mildiou de la tomate (Phytophthora infestans) — Conditions favorables
- Mildiou de la tomate (Phytophthora infestans) — Traitement en agriculture biologique
- Mildiou de la tomate (Phytophthora infestans) — Planification du traitement et météo
- Mildiou de la tomate (Phytophthora infestans) — Mesures prophylactiques immédiates
- Bonnes pratiques d'application (règles générales)
- Mesures sans risque en cas de diagnostic incertain
- Symptômes distinctifs (mildiou)

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr

### high_virus

Photo `data/processed/tomato/images/val/val_0025.jpg` · trace `traces/20261225-142242-c989ec.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mosaïque (score 0.88).
- Traitement : aucun (suspicion de virus, à confirmer par une analyse en laboratoire).
- Examen par un expert demandé.

**Diagnostic probable**
Confiance élevée : c_max = 0.88, delta = 0.88 – la classe « mosaïque » est la seule détectée. Aucun autre diagnostic concurrent. Risque de lavage faible (pluie prévue dans ≈ 18 h) ; la météo n’influence pas le diagnostic de mosaïque.

**Actions immédiates**
- Aucun traitement curatif n’existe ; ne pas appliquer de produit.
- Arracher et détruire les plants atteints (hors compost).
- Manipuler les plants suspects en dernier, se laver les mains et désinfecter les outils entre chaque plant.
- Utiliser des semences et plants certifiés, privilégier des variétés résistantes.
- Isoler ou marquer les plants suspects, retirer les feuilles les plus atteintes (hors compost), arroser au pied, aérer la végétation et surveiller l’évolution pendant 48 h.

**Planification du traitement**
Aucun traitement phytosanitaire n’est recommandé ; la gestion repose sur les mesures sanitaires ci‑dessus. Une analyse en laboratoire est indispensable pour confirmer le virus.

**Vérifications demandées**
- Pouvez‑vous confirmer que les plants suspects sont isolés et que les feuilles les plus atteintes ont été retirées ?
- Disposez‑vous de semences ou plants certifiés ?
- Pouvez‑vous organiser une analyse en laboratoire (ex. ELISA ou PCR) pour identifier le virus ?

**Sources**
- *Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Mesures immédiates*
- *Règles générales et principe de précaution — Bonnes pratiques d'application*
- *Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain*
- *Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Transmission et réglementation*
- *Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Symptômes distinctifs*

*Cas transmis à l’expert agronome (référence 20261225‑142303‑9d4665) ; en attendant le retour, appliquer uniquement les mesures sanitaires ci‑dessus.*

**Avertissements des fiches**
- Un diagnostic de virus sur photo reste incertain : une analyse en laboratoire est nécessaire.
- En cas de suspicion de ToBRFV (organisme réglementé), se rapprocher de la FREDON ou du SRAL.

Liens des fiches consultées : https://gd.eppo.int/reporting/article-8026 ; https://www.semae.fr/uploads/4_Info-phyto-n4_DQCO__.pdf ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj

### moderate_two_diseases

Photo `data/processed/tomato/images/val/val_0044.jpg` · trace `traces/20261225-142440-9ec0b7.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, alternariose (score 0.80).
- Hypothèse concurrente : gale bactérienne (score 0.14).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable** – régime modéré, confiance 0.80 pour **alternariose**, delta 0.65 vs **gale bactérienne**. Pression météo : *alternariose* faible, risque de lessivage élevé, pluie attendue dans ≈ 6 h.

**Actions immédiates**
- Isoler les plants suspectés et retirer les feuilles les plus atteintes (hors compost).
- Arroser au pied, jamais sur le feuillage.
- Désinfecter les outils entre chaque manipulation.
- Maintenir le feuillage sec ; éviter toute pulvérisation tant que la pluie est prévue (risque de lessivage élevé).

**Planification du traitement**
- **Si les taches présentent les anneaux concentriques et un halo jaune** (symptômes typiques de l’alternariose) : appliquer du cuivre autorisé en agriculture biologique **après** la pluie, sur feuillage sec, en respectant le plafond annuel de 4 kg / ha et les consignes d’étiquette.
- **Si les taches sont petites (2‑3 mm), graisseuses, avec halo jaune** (symptômes typiques de la gale bactérienne) : aucun traitement curatif n’est disponible ; le cuivre peut être utilisé en prévention uniquement, toujours après la pluie et dans les limites réglementaires.

Dans les deux cas, reporter toute pulvérisation jusqu’à ce que le feuillage soit sec et que la pluie soit passée (≥ 12 h sans précipitations).

**Vérifications demandées**
- Les taches brunes présentent‑elles des anneaux concentriques (aspect de cible) ?
- Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

**Sources**
- *Alternariose de la tomate – Symptômes distinctifs* (mode bio)
- *Alternariose – Conditions favorables & Planification du traitement* (mode bio)
- *Gale bactérienne de la tomate – Symptômes distinctifs* (mode bio)
- *Mesures sans risque en cas de diagnostic incertain* (général)
- *Traitement en agriculture biologique – cuivre* (mode bio)

Liens des fiches consultées : https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5202/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/24048/Tropileg-A-tomatophila ; https://ephytia.inrae.fr/en/D/9255 ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### moderate_known_confusion

Photo `data/processed/tomato/images/val/val_0038.jpg` · trace `traces/20261225-142640-5875c9.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, septoriose (score 0.76).
- Hypothèse concurrente : gale bactérienne, non détectée, mais le modèle prédit souvent « septoriose » à sa place (données de validation).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance modérée (c_max = 0.76) – YOLO : septoriose 0.755 ; hypothèse concurrente : gale bactérienne.
Météo : humidité moyenne 93 % sur 48 h, précipitations attendues dans 6 h (risque de lavage élevé). Ces conditions favorisent les deux maladies, d’où la nécessité de vérifier les symptômes distinctifs.

**Actions immédiates**
- Isoler le plant suspect et retirer les feuilles atteintes (hors compost).
- Arroser au pied, éviter toute irrigation foliaire tant que le feuillage reste mouillé.
- Désinfecter les outils entre chaque manipulation.
- Surveiller l’évolution pendant 48 h et refaire une photo nette (face supérieure et inférieure).

**Planification du traitement**
- Si les minuscules points noirs au centre des taches sont observés → probable septoriose : appliquer du cuivre autorisé en bio **après** la pluie, sur feuillage sec, en respectant la dose et le délai d’attente indiqués sur l’étiquette.
- Si les lésions sont petites (2‑3 mm), graisseuses, avec halo jaune → probable gale bactérienne : le cuivre peut être utilisé en prévention, mais aucun traitement curatif n’est disponible en bio.

Dans les deux cas, reporter toute pulvérisation jusqu’à ce que le feuillage soit sec et que la pluie prévue soit passée (risque de lavage élevé).

**Vérifications demandées**
- Voyez‑vous de minuscules points noirs au centre des taches (à la loupe) ?
- Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

**Sources**
- Septoriose de la tomate (Septoria lycopersici) – Symptômes distinctifs, Conditions favorables, Traitement en agriculture biologique, Planification du traitement et météo.
- Gale bactérienne de la tomate (Xanthomonas spp.) – Symptômes distinctifs, Conditions favorables, Traitement en agriculture biologique.

**Avertissements des fiches**
- La septoriose semble peu se manifester actuellement en France (INRAE) : ce diagnostic mérite une confirmation.

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/20871/Tomate-Septoriose-Septoria-lycopersici ; https://blogs.cornell.edu/livegpath/?p=50 ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### low_weak_disease

Photo `data/processed/tomato/images/val/val_0054.jpg` · trace `traces/20261225-142838-b82420.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible (score maximal 0.44), aucun diagnostic fiable.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Confiance : faible (c_max = 0.44, delta_c = 0.11).
Classe la plus probable : *maladie des feuilles jaunes en cuillère (TYLCV)* (confidence = 0.441).
Classe concurrente : *mosaïque* (confidence = 0.33).
Aucune donnée météo n’a été sollicitée (régime = low).

**Actions immédiates**
- Isoler la plante suspectée des autres plants.
- Retirer les feuilles les plus atteintes et les éliminer hors du compost (incinération ou enlèvement).
- Arroser à la base du plant, éviter le mouillage du feuillage.
- Assurer une bonne aération du parcelle (espacement, ventilation).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic n’est pas confirmé. Le cas a été transmis à un expert agronome (référence : 20261225‑142845‑119606). En attendant le retour, ne pas appliquer de produit.

**Vérifications demandées**
- Pouvez‑vous fournir une nouvelle photo, prise en lumière naturelle, en gros plan net, montrant **la face supérieure** et **la face inférieure** de la même feuille ?
- Indiquez, si possible, la date d’apparition des symptômes et tout antécédent de vecteurs (pucerons, aleurodes).

**Sources**
- Aucun traitement recommandé (données de la file d’attente d’expertise).

### low_uncertain_healthy

Photo `data/processed/tomato/images/val/val_0029.jpg` · trace `traces/20261225-143010-149807.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, feuille saine possible (score 0.69) mais pas assez sûre pour conclure.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible – confiance maximale (c_max) = 0,69 (feuille saine) – aucune autre classe détectée avec un score proche. Aucun indice météorologique disponible (régime faible, le service météo n’a pas été sollicité).

**Actions immédiates**
Aucune mesure curative n’est recommandée pour le moment ; le diagnostic reste incertain.

**Planification du traitement**
Pas de traitement à appliquer sur la base de cette photo. Attendez de pouvoir confirmer l’état de la plante avec des observations plus précises.

**Vérifications demandées**
- Reprenez une photo en lumière naturelle, en gros plan net, de la **face supérieure ET de la face inférieure** de la feuille suspectée.
- Continuez à observer la plante : signalez tout nouveau symptôme (taches, décoloration, dépérissement) dès qu’il apparaît.

**Sources**
Aucune source spécifique n’est citée, car aucun trouble n’a pu être identifié avec certitude.

### robustness_corrupted_photo

Photo `generated:corrupted` · trace `traces/20261225-143157-b79c56.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, aucune maladie reconnue de façon fiable sur cette photo.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible – aucune détection fiable (c_max = 0.00, delta_c = 0.00). Aucun score de classe n’est disponible et aucune donnée météo n’a été sollicitée.

**Actions immédiates**
- Isoler la plante suspectée des autres plants du parcelle.
- Retirer les feuilles les plus atteintes ; les éliminer hors du compost (incinération ou mise au rebut).
- Arroser à la base du plant, éviter le mouillage des feuilles.
- Assurer une bonne aération du couvert végétal (espacement, ventilation naturelle).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic n’est pas confirmé. Le cas a été transmis à l’expert agronome (référence : 20261225‑143157‑b7a8ab). En attendant le retour, ne pas appliquer de produit.

**Vérifications demandées**
- Pouvez‑vous fournir une nouvelle photo ?
  - En lumière naturelle, nette, en gros plan.
  - Montrer **la face supérieure** et **la face inférieure** de la même feuille.

**Sources**
Aucune source citée (diagnostic en attente d’expertise).

### robustness_weather_down

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261225-143309-f2c3a2.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : indisponible, aucun conseil ne dépend donc de la pluie.

**Diagnostic probable** – confiance élevée (c_max = 0.91, aucune autre hypothèse détectée), traitement autorisé, météo non disponible.

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants présentant des lésions visibles.
- Cesser l’arrosage par aspersion ; arroser au pied le matin.
- Aérer la canopée : tuteurer, espacer les plants, ventiler sous abri.
- Nettoyer les outils et se laver les mains après manipulation.

**Planification du traitement**
- Utiliser du cuivre autorisé en agriculture biologique (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) en respectant la dose maximale de 4 kg / ha/an et le délai avant récolte indiqué sur l’étiquette.
- Appliquer sur feuillage sec, hors vent, et uniquement si aucune pluie n’est prévue dans les heures qui suivent ; comme les données météo sont indisponibles, il faut attendre que le feuillage soit complètement sec et qu’aucune averse ne soit attendue avant d’appliquer.
- Renouveler la protection après chaque pluie importante ou dès l’apparition de nouvelles feuilles.

**Vérifications demandées**
- Confirmer que l’irrigation se fait au pied et non par aspersion.
- Vérifier que le produit à base de cuivre choisi est bien autorisé pour la tomate en bio (consultation du catalogue e‑phy.anses.fr).

**Sources**
- *Mildiou de la tomate (Phytophthora infestans) — Conditions favorables*
- *Mildiou de la tomate (Phytophthora infestans) — Traitement en agriculture biologique*
- *Mildiou de la tomate (Phytophthora infestans) — Planification du traitement et météo*
- *Mildiou de la tomate (Phytophthora infestans) — Mesures prophylactiques immédiates*
- *Règles générales et principe de précaution — Bonnes pratiques d'application*

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr
