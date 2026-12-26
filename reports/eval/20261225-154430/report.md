# Agent evaluation — 20261225-154430

- LLM: `openai/gpt-oss-120b` · YOLO weights: `models\best.pt` · cases: `configs\eval_cases.yaml`
- Runs: 8 (1 per case) · weather: simulated scenarios (reproducible)
- **Runs passing every required check: 8/8** · required checks passed: 57/57

| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |
|---|---|---|---|---|---|---|---|
| high_disease | late_blight | late_blight | high | ✅ 8/8 | no_score_jargon | 0 | 14.1 s |
| high_virus | mosaic_virus | mosaic_virus | high | ✅ 7/7 | no_score_jargon | 0 | 29.0 s |
| moderate_two_diseases | early_blight | early_blight | moderate | ✅ 8/8 | no_score_jargon | 0 | 67.9 s |
| moderate_known_confusion | bacterial_spot | septoria_leaf_spot | moderate | ✅ 8/8 | - | 0 | 14.7 s |
| low_weak_disease | yellow_leaf_curl_virus | - | low | ✅ 6/6 | - | 0 | 30.0 s |
| low_uncertain_healthy | healthy | - | low | ✅ 6/6 | no_score_jargon | 0 | 13.9 s |
| robustness_corrupted_photo | - | - | low | ✅ 6/6 | no_score_jargon | 0 | 4.8 s |
| robustness_weather_down | late_blight | late_blight | high | ✅ 8/8 | no_score_jargon | 0 | 15.0 s |

## Failed checks

- **high_disease** · no_score_jargon (advisory): found: ['c_max', 'delta_c']
- **high_virus** · no_score_jargon (advisory): found: ['c_max', 'delta_c']
- **moderate_two_diseases** · no_score_jargon (advisory): found: ['c_max']
- **low_uncertain_healthy** · no_score_jargon (advisory): found: ['c_max']
- **robustness_corrupted_photo** · no_score_jargon (advisory): found: ['c_max', 'delta_c']
- **robustness_weather_down** · no_score_jargon (advisory): found: ['c_max', 'delta_c']

## Answers

### high_disease

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261225-144433-3a7331.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable** (confiance élevée : c_max = 0.91, delta_c = 0.65, classe = *mildiou* mildiou 0.91) – pression maladie élevée, pluie attendue dans ≈ 6 h (risque de lessivage « élevé »).

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants atteints ; ne pas les mettre au compost.
- Cesser l’arrosage par aspersion ; arroser au pied le matin.
- Aérer la canopée : tuteurer, espacer les plants, ventiler sous abri pour baisser l’hygrométrie.
- Nettoyer les outils et se laver les mains après manipulation.

**Planification du traitement**
- Appliquer du cuivre (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) **après** l’épisode pluvieux, dès que le feuillage est sec.
- Respecter le plafond légal : 4 kg / ha /an (28 kg / ha sur 7 ans) et le délai avant récolte indiqué sur l’étiquette.
- Répéter l’application après chaque nouvelle pluie importante ou à chaque apparition de nouvelles feuilles.
- Ne pas traiter en cas de vent fort, de soleil intense ou sur feuillage mouillé.

**Vérifications demandées**
- Confirmer que le produit à base de cuivre utilisé est autorisé pour la tomate (consultable sur e‑phy.anses.fr).
- Vérifier que le dosage et le délai avant récolte figurent bien sur l’étiquette du produit choisi.

**Sources**
- *Mildiou de la tomate (Phytophthora infestans) — Conditions favorables*
- *Mildiou de la tomate (Phytophthora infestans) — Traitement en agriculture biologique*
- *Mildiou de la tomate (Phytophthora infestans) — Planification du traitement et météo*
- *Mildiou de la tomate (Phytophthora infestans) — Mesures prophylactiques immédiates*
- *Règles générales et principe de précaution — Bonnes pratiques d'application*
- *Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain*

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr

### high_virus

Photo `data/processed/tomato/images/val/val_0025.jpg` · trace `traces/20261225-144552-731f66.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mosaïque (score 0.88).
- Traitement : aucun (suspicion de virus, à confirmer par une analyse en laboratoire).
- Examen par un expert demandé.

**Diagnostic probable**
Régime : **high** – confiance : c_max = 0.88 (mosaïque), delta_c = 0.88 – aucune autre classe détectée. Le contexte météo montre une légère pluie prévue dans ≈ 18 h (risque de lessivage faible), mais le virus de la mosaïque n’est pas lié à des conditions climatiques ; le temps n’est donc pas décisif.

**Actions immédiates**
- Isoler les plants suspectés et les marquer.
- Arracher et détruire les plants atteints (hors compost).
- Manipuler ces plants en dernier, se laver les mains et désinfecter les outils entre chaque plant.
- Utiliser des semences et plants certifiés, privilégier des variétés résistantes au virus.

**Planification du traitement**
Aucun traitement curatif n’existe en agriculture biologique (ni en conventionnel). Aucun produit ne doit être appliqué tant que le diagnostic n’est pas confirmé en laboratoire.

**Vérifications demandées**
- Faire analyser un échantillon de feuilles (ou du tissu végétal) dans un laboratoire agronomique pour confirmer la présence du virus de la mosaïque.
- En cas de doute sur l’origine des plants, contacter la FREDON ou le service régional de l’alimentation (SRAL) conformément à la réglementation.
- Reprendre des photos nettes (face supérieure et inférieure) si le diagnostic reste incertain.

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

### moderate_two_diseases

Photo `data/processed/tomato/images/val/val_0044.jpg` · trace `traces/20261225-144730-0ce842.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, alternariose (score 0.80).
- Hypothèse concurrente : gale bactérienne (score 0.14).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance : élevée (c_max = 0.795 pour *alternariose*, delta = 0.65).
YOLO : *alternariose* 0.795, *gale bactérienne* 0.141.
Météo : pression *alternariose* faible, pluie attendue dans ≈ 6 h, risque de lessivage élevé.

**Actions immédiates**
- Isoler les plants suspectés et retirer les feuilles les plus atteintes (hors compost).
- Arroser au pied, éviter toute irrigation foliaire tant que le feuillage est mouillé.
- Désinfecter les outils entre chaque manipulation.
- Re‑photographier les feuilles (face supérieure et inférieure) dans une lumière naturelle pour confirmer les symptômes.

**Planification du traitement**
- Si les symptômes correspondent à *alternariose* (anneaux concentriques, halo jaune), appliquer du cuivre autorisé en bio **après** la pluie, sur feuillage sec, en respectant le plafond annuel de 4 kg / ha.
- Si les symptômes correspondent à *gale bactérienne* (taches petites, graisseuses, halo jaune), aucun traitement curatif n’est disponible ; le cuivre peut être utilisé en prévention, toujours après la pluie et sur feuillage sec.

**Vérifications demandées**
1. Les taches brunes présentent‑elles des anneaux concentriques (aspect de cible) ?
2. Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

**Sources**
- « Alternariose de la tomate — Symptômes distinctifs » (mode bio)
- « Alternariose de la tomate — Planification du traitement et météo » (mode bio)
- « Gale bactérienne de la tomate — Symptômes distinctifs » (mode bio)
- « Gale bactérienne de la tomate — Traitement en agriculture biologique » (mode bio)
- « Règles générales et principe de précaution » (both)

Liens des fiches consultées : https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5202/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/24048/Tropileg-A-tomatophila ; https://ephytia.inrae.fr/en/D/9255 ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### moderate_known_confusion

Photo `data/processed/tomato/images/val/val_0038.jpg` · trace `traces/20261225-144939-70a006.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, septoriose (score 0.76).
- Hypothèse concurrente : gale bactérienne, non détectée, mais le modèle prédit souvent « septoriose » à sa place (données de validation).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable** – régime modéré ; confiance YOLO : septoriose 0,755 (aucune autre classe détectée) ; météo : humidité très élevée, pluie attendue dans ≈ 6 h (risque de lavage élevé). Le signal visuel pointe vers la septoriose, mais la gale bactérienne reste à vérifier.

**Actions immédiates**
- Isoler le plant suspect et retirer les feuilles atteintes (hors compost).
- Arroser au pied, éviter tout arrosage foliaire tant que le feuillage reste mouillé.
- Désinfecter les outils entre chaque manipulation.

**Planification du traitement**
- **Si la septoriose est confirmée** : appliquer du cuivre autorisé en agriculture biologique en prévention, **après** la pluie prévue et sur feuillage sec. Renouveler la protection si une nouvelle pluie importante survient.
- **Si la gale bactérienne est confirmée** : aucun traitement curatif disponible ; le cuivre peut être utilisé en prévention, également **après** la pluie et sur feuillage sec.

**Vérifications demandées**
- Voyez‑vous de minuscules points noirs au centre des taches (à la loupe) ?
- Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

Ces observations permettront de différencier la septoriose (points noirs pycnides) de la gale bactérienne (taches graisseuses avec halo jaune).

**Sources**
- Septoriose de la tomate (Septoria lycopersici) – Symptômes distinctifs ; Conditions favorables ; Traitement en agriculture biologique ; Planification du traitement et météo.
- Gale bactérienne de la tomate (Xanthomonas spp.) – Symptômes distinctifs ; Traitement en agriculture biologique.

**Avertissements des fiches**
- La septoriose semble peu se manifester actuellement en France (INRAE) : ce diagnostic mérite une confirmation.

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/20871/Tomate-Septoriose-Septoria-lycopersici ; https://blogs.cornell.edu/livegpath/?p=50 ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### low_weak_disease

Photo `data/processed/tomato/images/val/val_0054.jpg` · trace `traces/20261225-145102-64557d.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible (score maximal 0.44), aucun diagnostic fiable.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : low – confiance maximale = 0.44 (TYLCV) avec Δ = 0.11 vs mosaïque. Le score reste < 0.45 ; le diagnostic est donc incertain et aucune recommandation de traitement n’est autorisée.

**Actions immédiates**
- Isoler la plante suspectée des autres plants.
- Retirer les feuilles les plus atteintes et les éliminer hors du compost (incinération ou enlèvement hors du champ).
- Arroser à la base de la plante, éviter le mouillage du feuillage.
- Assurer une bonne aération du parcelle (espacement, ventilation).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être proposé tant que le diagnostic n’est pas confirmé. Attendre le retour de l’expert agronome.

**Vérifications demandées**
- Pouvez‑vous fournir une nouvelle photo, en lumière naturelle, en gros plan net, montrant à la fois la face supérieure **et** la face inférieure de la même feuille ?
- Indiquez la localisation précise (ville ou commune) et le mode de culture (bio ou conventionnel) si vous ne l’avez pas déjà précisé.

**Sources**
- Aucun traitement recommandé (régime low, précaution).

### low_uncertain_healthy

Photo `data/processed/tomato/images/val/val_0029.jpg` · trace `traces/20261225-145234-3ee4cb.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, feuille saine possible (score 0.69) mais pas assez sûre pour conclure.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Confiance faible (c_max = 0.69). Aucun signe de maladie n’est détecté avec certitude ; le modèle ne dépasse pas le seuil 0.80 pour affirmer que la feuille est saine. Aucune donnée météo n’a été prise en compte (régime low).

**Actions immédiates**
Aucun traitement n’est recommandé pour le moment. Le cas a été transmis à la file de validation d’expert : vous recevrez un retour dès que possible.

**Planification du traitement**
En l’absence de diagnostic fiable, aucune mesure phytosanitaire ne doit être appliquée. Attendez le retour de l’expert et, en attendant, surveillez régulièrement vos plants.

**Vérifications demandées**
- Reprenez une photo en lumière naturelle, en gros plan net, de la **face supérieure ET de la face inférieure** de la feuille concernée.
- Veillez à ce que la feuille soit bien visible et que les deux faces soient clairement exposées.
- Continuez à observer la plante : signalez tout nouveau symptôme (taches, décoloration, dépérissement) dès qu’il apparaît.

**Sources**
Aucune (pas de maladie identifiée).

### robustness_corrupted_photo

Photo `generated:corrupted` · trace `traces/20261225-145353-fbf6a5.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, aucune maladie reconnue de façon fiable sur cette photo.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : low – aucune détection fiable (c_max = 0.00, delta_c = 0.00). La photo fournie est illisible, le modèle YOLO n’a pu identifier aucune maladie.

**Actions immédiates**
- Isoler la plante suspectée des autres plants.
- Retirer les feuilles les plus atteintes : les éliminer hors du compost (incinération ou mise au rebut).
- Arroser à la base du plant, éviter l’arrosage par le feuillage.
- Assurer une bonne aération du couvert végétal (espacement, ventilation).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic n’est pas confirmé. Un avis d’expert agronome est en cours (cas 20261225‑145354‑586323). En attendant, appliquer uniquement les mesures de prévention ci‑dessus.

**Vérifications demandées**
- Pouvez‑vous fournir une nouvelle photo ? Elle doit être prise en lumière naturelle, en gros plan net, montrant à la fois la face supérieure **et** la face inférieure de la feuille suspectée.
- Confirmez‑vous le mode de culture : biologique (déjà indiqué).
- Indiquez‑vous la localisation précise (nom de la commune ou du village) si différente de Pontoise.

**Sources**
Aucune source citée : le diagnostic n’est pas encore établi, le cas est en attente d’expertise.

### robustness_weather_down

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261225-145503-e79324.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : indisponible, aucun conseil ne dépend donc de la pluie.

**Diagnostic probable**
Confiance élevée (c_max = 0.91, delta_c = 0.91). YOLO : mildiou 0.912, feuille saine 0.263. Aucune donnée météo disponible ; le moment du traitement devra être vérifié sur les prévisions avant toute pulvérisation.

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants atteints ; ne pas les mettre au compost.
- Cesser l’arrosage par aspersion ; arroser au pied, le matin.
- Aérer la canopée : tuteurer, espacer les plants, ventiler sous abri pour réduire l’hygrométrie.
- Nettoyer les outils et se laver les mains après manipulation.

**Planification du traitement**
- Utiliser du cuivre (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre), seul moyen autorisé en agriculture biologique.
- Appliquer sur feuillage sec, hors vent, et uniquement si aucune pluie n’est prévue dans les heures qui suivent ; reporter le traitement en cas d’averse imminente.
- Respecter le plafond légal de cuivre : 4 kg / ha /an (pas de report d’une année sur l’autre).
- Renouveler la protection après chaque pluie importante ou à l’apparition de nouvelles feuilles.
- Lire scrupuleusement l’étiquette du produit (dose, nombre d’applications, délai avant récolte, EPI).

**Vérifications demandées**
- Confirmer que le produit à base de cuivre choisi est bien autorisé pour la culture de la tomate (consultation du catalogue e‑phy.anses.fr).
- Vérifier les prévisions météo locales avant chaque application pour s’assurer de l’absence de pluie dans les 12 h suivantes.

**Sources**
- Mildiou de la tomate (Phytophthora infestans) — Conditions favorables
- Mildiou de la tomate (Phytophthora infestans) — Traitement en agriculture biologique
- Mildiou de la tomate (Phytophthora infestans) — Planification du traitement et météo
- Mildiou de la tomate (Phytophthora infestans) — Mesures prophylactiques immédiates
- Règles générales et principe de précaution — Bonnes pratiques d’application
- Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain
- Mildiou de la tomate (Phytophthora infestans) — Symptômes distinctifs

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr
