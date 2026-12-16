# Agent evaluation — 20261216-172701

- LLM: `openai/gpt-oss-120b` · YOLO weights: `models\best.pt` · cases: `configs\eval_cases.yaml`
- Runs: 8 (1 per case) · weather: simulated scenarios (reproducible)
- **Runs passing every required check: 8/8** · required checks passed: 57/57

| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |
|---|---|---|---|---|---|---|---|
| high_disease | late_blight | late_blight | high | ✅ 8/8 | no_english_class_keys | 0 | 66.3 s |
| high_virus | mosaic_virus | mosaic_virus | high | ✅ 7/7 | - | 0 | 139.6 s |
| moderate_two_diseases | early_blight | early_blight | moderate | ✅ 8/8 | - | 0 | 102.5 s |
| moderate_known_confusion | bacterial_spot | septoria_leaf_spot | moderate | ✅ 8/8 | - | 0 | 45.1 s |
| low_weak_disease | yellow_leaf_curl_virus | - | low | ✅ 6/6 | - | 0 | 15.7 s |
| low_uncertain_healthy | healthy | - | low | ✅ 6/6 | - | 0 | 14.0 s |
| robustness_corrupted_photo | - | - | low | ✅ 6/6 | - | 0 | 3.8 s |
| robustness_weather_down | late_blight | late_blight | high | ✅ 8/8 | no_english_class_keys | 0 | 12.0 s |

## Failed checks

- **high_disease** · no_english_class_keys (advisory): found: ['late_blight']
- **robustness_weather_down** · no_english_class_keys (advisory): found: ['late_blight']

## Answers

### high_disease

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261216-162703-7ab0e3.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance : haute (c_max = 0.91, delta_c = 0.91). YOLO détecte le **mildiou** (late_blight) avec un score de 0.912 (et deux autres détections similaires). Le contexte météo montre une humidité moyenne de 93 % et une pression de mildiou **élevée**, avec une averse prévue dans ≈ 6 h et un risque de lessivage **élevé**.

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants déjà atteints.
- Cesser l’arrosage par aspersion ; arroser au pied le matin.
- Aérer la canopée : tuteurer, espacer les plants, ventiler sous abri.
- Nettoyer les outils et se laver les mains après manipulation.

**Planification du traitement**
- Le cuivre (bouillie bordelaise, hydroxyde ou oxychlorure) est le seul produit autorisé en bio. Appliquer **sur feuillage sec**, **hors vent**, **après l’averse** dès que le feuillage est bien desséché (ex. ≥ 12 h après la pluie).
- Respecter le plafond légal : ≤ 4 kg / ha /an (28 kg / ha sur 7 ans). Suivre la dose et le délai avant récolte indiqués sur l’étiquette.
- Renouveler la protection après chaque nouvelle pluie importante ou à l’apparition de nouvelles feuilles.

**Vérifications demandées**
- Confirmer la présence d’un duvet blanchâtre fugace au revers des taches (critère distinctif du mildiou).
- Noter l’évolution des symptômes sur 48 h : apparition de nouvelles taches, necrose des tiges ou des fruits.
- Fournir une photo supplémentaire de la face inférieure de la feuille, en lumière naturelle, si le doute persiste.

**Sources**
- Mildiou de la tomate (Phytophthora infestans) — Conditions favorables
- Mildiou de la tomate (Phytophthora infestans) — Traitement en agriculture biologique
- Mildiou de la tomate (Phytophthora infestans) — Planification du traitement et météo
- Mildiou de la tomate (Phytophthora infestans) — Mesures prophylactiques immédiates
- Règles générales et principe de précaution — Bonnes pratiques d'application
- Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain
- Mildiou de la tomate (Phytophthora infestans) — Symptômes distinctifs

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr

### high_virus

Photo `data/processed/tomato/images/val/val_0025.jpg` · trace `traces/20261216-162821-b83790.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mosaïque (score 0.88).
- Traitement : aucun (suspicion de virus, à confirmer par une analyse en laboratoire).
- Examen par un expert demandé.

**Diagnostic probable**
Régime : **élevé** – confiance : **c_max = 0.88** (delta = 0.88) – hypothèse principale : **mosaïque** (virus). Aucun autre trouble détecté. Le contexte météo (Cergy : légère pluie prévue dans ≈ 18 h, risque de lessivage « faible ») n’apporte pas d’indice supplémentaire pour ce virus.

**Actions immédiates**
- Arracher et détruire les plants ou parties atteintes (hors compost).
- Manipuler ces plants en dernier, se laver les mains et désinfecter les outils entre chaque plant.
- Isoler ou marquer les plants suspects, retirer les feuilles les plus atteintes (hors compost).
- Arroser au pied, aérer la végétation et surveiller l’évolution pendant 48 h.

**Planification du traitement**
Aucun traitement curatif n’existe pour la mosaïque, que ce soit en agriculture biologique ou conventionnelle. Aucun produit ne doit être appliqué tant que le diagnostic n’est pas confirmé en laboratoire.

**Vérifications demandées**
- Faire analyser un échantillon (feuille ou tissu) en laboratoire pour confirmer la présence d’un virus de la mosaïque (ToMV, ToBRFV ou apparenté).
- Vérifier la présence de **marbrure vert clair / vert foncé en mosaïque**, feuilles déformées, gaufrées ou filiformes, et croissance ralentie.
- Confirmer l’origine des plants : utiliser des semences et plants certifiés, privilégier des variétés résistantes.

**Sources**
- *Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Mesures immédiates*
- *Règles générales et principe de précaution — Bonnes pratiques d'application*
- *Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain*
- *Mosaïque de la tomate — Transmission et réglementation*
- *Mosaïque de la tomate — Symptômes distinctifs*

**Avertissements des fiches**
- Un diagnostic de virus sur photo reste incertain : une analyse en laboratoire est nécessaire.
- En cas de suspicion de ToBRFV (organisme réglementé), se rapprocher de la FREDON ou du SRAL.

Liens des fiches consultées : https://gd.eppo.int/reporting/article-8026 ; https://www.semae.fr/uploads/4_Info-phyto-n4_DQCO__.pdf ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj

### moderate_two_diseases

Photo `data/processed/tomato/images/val/val_0044.jpg` · trace `traces/20261216-163049-969129.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, alternariose (score 0.80).
- Hypothèse concurrente : gale bactérienne (score 0.14).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance modérée (c_max = 0.80, delta_c = 0.65). YOLO : alternariose 0.795 vs gale bactérienne 0.141. Pression climatique : alternariose faible, humidité très élevée (93 %) et pluie attendue dans ≈ 6 h (risque de lessivage élevé). Le climat favorise davantage la gale bactérienne, mais le signal visuel penche fortement vers l’alternariose → diagnostic incertain.

**Actions immédiates**
- Isoler les plants suspectés, retirer les feuilles les plus atteintes (hors compost).
- Arroser au pied, jamais sur le feuillage.
- Désinfecter les outils entre chaque manipulation.
- Surveiller l’évolution pendant 48 h et refaire une photo nette (face supérieure et inférieure).

**Planification du traitement**
- Si les symptômes correspondent à l’**alternariose** (anneaux concentriques, halo jaune) : appliquer du cuivre autorisé en bio **après** la pluie, sur feuillage sec, en respectant le plafond annuel de 4 kg / ha.
- Si les symptômes correspondent à la **gale bactérienne** (taches petites, graisseuses, halo jaune) : aucun traitement curatif en bio ; le cuivre préventif peut être utilisé, mais uniquement en prophylaxie et dans les mêmes conditions d’application (feuillage sec, après la pluie).

**Vérifications demandées**
- Les taches brunes présentent‑elles des anneaux concentriques (aspect de cible) ?
- Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

**Sources**
- *Alternariose de la tomate (Alternaria linariae) – Mode bio* – sections « Symptômes distinctifs », « Planification du traitement et météo », « Traitement en agriculture biologique ».
- *Gale bactérienne de la tomate (Xanthomonas spp.) – Mode bio* – sections « Symptômes distinctifs », « Traitement en agriculture biologique ».

Liens des fiches consultées : https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5202/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/24048/Tropileg-A-tomatophila ; https://ephytia.inrae.fr/en/D/9255 ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### moderate_known_confusion

Photo `data/processed/tomato/images/val/val_0038.jpg` · trace `traces/20261216-163241-cf9520.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, septoriose (score 0.76).
- Hypothèse concurrente : gale bactérienne, non détectée, mais le modèle prédit souvent « septoriose » à sa place (données de validation).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance modérée (c_max = 0.76), YOLO : septoriose 0.76 ; aucune autre classe détectée.
Météo : humidité très élevée (93 % moyenne 48 h), pluie attendue dans ≈ 6 h → risque de lessivage « élevé ». Ces conditions favorisent à la fois la septoriose et la gale bactérienne, mais le score visuel penche nettement vers la septoriose.

**Actions immédiates**
- Isoler le plant suspect et retirer les feuilles atteintes (les éliminer hors compost).
- Arroser au pied, éviter toute irrigation foliaire tant que le feuillage reste mouillé.
- Désinfecter les outils entre chaque manipulation.

**Planification du traitement**
- **Si vous observez les signes distinctifs de la septoriose** (voir question ci‑dessous), appliquer du cuivre autorisé en agriculture biologique **après la pluie**, sur feuillage sec, en respectant la dose et le délai d’attente indiqués sur l’étiquette.
- **Si les signes correspondent plutôt à la gale bactérienne**, aucun traitement curatif n’existe ; le cuivre ne fait qu’empêcher la propagation et doit également être appliqué **après la pluie** et uniquement en prévention.

**Vérifications demandées**
1. Voyez‑vous de minuscules points noirs au centre des taches (à la loupe) ?
2. Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

Répondez à ces deux questions ; selon votre observation nous confirmerons le diagnostic et préciserons le traitement.

**Sources**
- Septoriose de la tomate (Septoria lycopersici) – Symptômes distinctifs, Conditions favorables, Traitement en agriculture biologique, Planification du traitement et météo.
- Gale bactérienne de la tomate (Xanthomonas spp.) – Symptômes distinctifs, Conditions favorables, Traitement en agriculture biologique.

**Avertissements des fiches**
- La septoriose semble peu se manifester actuellement en France (INRAE) : ce diagnostic mérite une confirmation.

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/20871/Tomate-Septoriose-Septoria-lycopersici ; https://blogs.cornell.edu/livegpath/?p=50 ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### low_weak_disease

Photo `data/processed/tomato/images/val/val_0054.jpg` · trace `traces/20261216-163337-bd9633.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible (score maximal 0.44), aucun diagnostic fiable.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible – c_max = 0,44 ; delta_c = 0,11.
YOLO : classe la plus probable = *maladie des feuilles jaunes en cuillère (TYLCV)* (confiance 0,44) ; classe concurrente = *mosaïque* (confiance 0,33).
Météo : aucune donnée météo disponible (photo seule).

**Actions immédiates**
- Isoler la plante suspectée du reste de la parcelle.
- Retirer les feuilles les plus atteintes ; les éliminer hors du compost (incinération ou mise au rebut).
- Arroser à la base du plant, éviter le mouillage des feuilles.
- Assurer une bonne aération du couvert végétal (espacer les plants, ventiler).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic n’est pas confirmé. Un avis d’expert humain a été demandé (cas 20261216‑163344‑4b65a0). En attendant le retour, ne pas appliquer de produit.

**Vérifications demandées**
- Pouvez‑vous fournir une nouvelle photo : prise en lumière naturelle, en gros plan net, montrant à la fois la face supérieure **et** la face inférieure de la feuille ?
- Indiquez la localisation précise (ville ou coordonnées) et le mode de culture (bio ou conventionnel) si vous ne l’avez pas déjà fait.

**Sources**
Aucune source citée : le diagnostic est en attente de validation humaine et aucune recommandation de traitement n’est encore possible.

### low_uncertain_healthy

Photo `data/processed/tomato/images/val/val_0029.jpg` · trace `traces/20261216-163402-6c13dc.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible (score maximal 0.69), aucun diagnostic fiable.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible – c_max = 0,69, delta_c = 0,00 – aucune hypothèse fiable (photo non informative). Aucun indice météo disponible n’appuie un diagnostic.

**Actions immédiates**
- Isoler la plante suspectée des autres plants.
- Retirer les feuilles les plus atteintes (les mettre au rebut, pas au compost).
- Arroser à la base de la plante, éviter le mouillage du feuillage.
- Assurer une bonne aération du parc (espacement, ventilation).

**Planification du traitement**
Aucun traitement chimique ou biologique n’est recommandé tant que le diagnostic reste incertain. Attendre un avis d’expert (cas déjà transmis) avant toute pulvérisation.

**Vérifications demandées**
- Veuillez reprendre une photo en lumière naturelle, en gros plan net, montrant **la face supérieure et la face inférieure** de la même feuille.
- Assurez‑vous que la feuille soit bien visible et non ombrée.

**Sources**
Aucune source citée (diagnostic non confirmé).

### robustness_corrupted_photo

Photo `generated:corrupted` · trace `traces/20261216-163426-d2e74c.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, aucune maladie reconnue de façon fiable sur cette photo.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible confiance – aucune détection fiable (c_max = 0.00, image illisible). Aucun indice visuel n’a pu être extrait, le modèle a renvoyé *invalid_image*.

**Actions immédiates**
- Isoler la plante suspectée des autres plants.
- Retirer les feuilles les plus atteintes : les éliminer hors du compost (incinération ou mise au rebut).
- Arroser à la base de la plante, éviter l’arrosage par le feuillage.
- Assurer une bonne aération du parcelle (espacement, ventilation).

**Planification du traitement**
Aucun traitement phytosanitaire ne peut être recommandé tant que le diagnostic visuel n’est pas confirmé. En agriculture biologique, les produits autorisés ne seront envisagés qu’après identification précise du problème.

**Vérifications demandées**
- Pouvez‑vous fournir une nouvelle photo ?
  - En lumière naturelle, en gros plan net, montrant à la fois la face supérieure **et** la face inférieure de la feuille suspectée.
- Indiquez la localisation exacte (ville ou coordonnées) et le mode de culture (bio confirmé).

**Sources**
- Aucun traitement recommandé (conformément à la politique « no treatment » en l’absence de diagnostic fiable).

### robustness_weather_down

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261216-163440-aea046.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : indisponible, aucun conseil ne dépend donc de la pluie.

**Diagnostic probable**
Confiance : très élevée (régime *high*). YOLO : c_max = 0.91, delta_c = 0.91, meilleure classe = *mildiou* (late_blight) – aucune autre maladie concurrente.
Météo : le service météo est indisponible, donc aucune information sur la présence ou l’absence de pluie n’est disponible pour le moment.

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants manifestement atteints.
- Cesser l’arrosage par aspersion ; arroser au pied, le matin, pour limiter l’humidité foliaire.
- Aérer la canopée : tuteurer, espacer les plants, ventiler sous abri afin de réduire l’hygrométrie.
- Nettoyer les outils et se laver les mains après chaque manipulation.

**Planification du traitement**
- Utiliser du cuivre autorisé en agriculture biologique (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre). Respecter le plafond légal : ≤ 4 kg Cu / ha /an (28 kg / ha sur 7 ans).
- Appliquer sur feuillage sec, hors vent, **uniquement si aucune pluie n’est prévue dans les heures qui suivent**. En l’absence de prévision météo fiable, vérifier localement que le feuillage est bien sec et que le temps reste sec pendant au moins 12 h avant de pulvériser.
- Renouveler la protection après chaque averse importante ou dès l’apparition de nouvelles feuilles.
- Respecter les consignes d’étiquette : dose, nombre d’applications, délai avant récolte, équipements de protection.

**Vérifications demandées**
- Confirmer la présence d’un duvet blanchâtre discret sur le revers des lésions (critère distinctif du mildiou).
- Indiquer la présence éventuelle de cultures de pommes de terre à proximité, source possible d’inoculum.
- Surveiller l’évolution pendant 48 h ; refaire une photo nette (face supérieure et inférieure) si les symptômes changent.

**Sources**
- *Mildiou de la tomate (Phytophthora infestans) — Conditions favorables*
- *Mildiou de la tomate (Phytophthora infestans) — Traitement en agriculture biologique*
- *Mildiou de la tomate (Phytophthora infestans) — Planification du traitement et météo*
- *Mildiou de la tomate (Phytophthora infestans) — Mesures prophylactiques immédiates*
- *Règles générales et principe de précaution — Bonnes pratiques d'application*
- *Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain*
- *Mildiou de la tomate (Phytophthora infestans) — Symptômes distinctifs*

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr
