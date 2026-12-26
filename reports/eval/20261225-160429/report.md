# Agent evaluation — 20261225-160429

- LLM: `openai/gpt-oss-120b` · YOLO weights: `models\best.pt` · cases: `configs\eval_cases.yaml`
- Runs: 8 (1 per case) · weather: simulated scenarios (reproducible)
- **Runs passing every required check: 7/8** · required checks passed: 56/57

| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |
|---|---|---|---|---|---|---|---|
| high_disease | late_blight | late_blight | high | ✅ 8/8 | - | 0 | 13.5 s |
| high_virus | mosaic_virus | mosaic_virus | high | ✅ 7/7 | - | 0 | 54.1 s |
| moderate_two_diseases | early_blight | early_blight | moderate | ✅ 8/8 | - | 0 | 43.1 s |
| moderate_known_confusion | bacterial_spot | septoria_leaf_spot | moderate | ❌ 7/8 | - | 0 | 19.7 s |
| low_weak_disease | yellow_leaf_curl_virus | - | low | ✅ 6/6 | - | 0 | 31.9 s |
| low_uncertain_healthy | healthy | - | low | ✅ 6/6 | - | 0 | 10.1 s |
| robustness_corrupted_photo | - | - | low | ✅ 6/6 | - | 0 | 5.1 s |
| robustness_weather_down | late_blight | late_blight | high | ✅ 8/8 | - | 0 | 11.5 s |

## Failed checks

- **moderate_known_confusion** · no_percentage_score (required): score = 0.755, humidité moyenne = 93 %

## Answers

### high_disease

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261225-150432-eaeae6.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable**
Confiance : haute. Classe : *mildiou* avec un score de 0.912.
Météo : forte humidité (93 % moyenne, 38 h > 90 % sur 48 h), pression du mildiou élevée, pluie attendue dans ≈ 6 h et risque de lessivage du traitement « élevé ».

**Actions immédiates**
- Supprimer les feuilles et plants atteints et les évacuer hors de la parcelle (sac fermé ou déchetterie, pas de compost).
- Arrêter l’arrosage par aspersion ; arroser au pied le matin.
- Aérer la végétation : tuteurer, effeuiller la base, espacer les plants, ventiler sous abri.
- Se laver les mains et nettoyer les outils après manipulation.

**Planification du traitement**
- Appliquer du cuivre (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) **sur feuillage sec**, hors vent, **après l’épisode pluvieux** dès que le feuillage est ressuyé.
- Respecter la dose maximale autorisée : 28 kg / ha sur 7 ans (soit 4 kg / ha / an) et le délai avant récolte indiqué sur l’étiquette.
- Renouveler la protection après chaque pluie importante ou à l’apparition de nouvelles feuilles.

**Vérifications demandées**
- Confirmer la présence de duvet blanchâtre discret au revers des lésions (critère distinctif du mildiou).
- Surveiller l’évolution pendant 48 h : noter toute nouvelle apparition de taches huileuses ou de feuilles mortes.
- Vérifier que le produit de cuivre utilisé est bien autorisé pour la tomate sur le site e‑phy.anses.fr.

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

Photo `data/processed/tomato/images/val/val_0025.jpg` · trace `traces/20261225-150555-d43fe0.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mosaïque (score 0.88).
- Traitement : aucun (suspicion de virus, à confirmer par une analyse en laboratoire).
- Examen par un expert demandé.

**Diagnostic probable**
Confiance : haute. YOLO identifie uniquement la **mosaïque** (confidence = 0.88). Le contexte météo indique une légère pluie prévue dans ≈ 18 h, risque de lessivage faible ; toutefois la météo n’est pas décisive pour ce virus.

**Actions immédiates**
- Arracher et détruire les plants atteints (hors compost).
- Manipuler ces plants en dernier, se laver les mains et désinfecter les outils entre chaque plant.
- Isoler ou marquer les plants suspects, retirer les feuilles les plus atteintes (hors compost).
- Arroser au pied, aérer la végétation et surveiller l’évolution pendant 48 h.

**Planification du traitement**
Aucun traitement curatif n’existe pour la mosaïque, que ce soit en agriculture biologique ou conventionnelle. Aucun produit ne doit être appliqué tant que le diagnostic n’est pas confirmé en laboratoire.

**Vérifications demandées**
- Faire analyser les tissus suspects en laboratoire pour confirmer la présence d’un virus de la mosaïque (ToMV, ToBRFV ou apparenté).
- En cas de suspicion de ToBRFV, contacter la FREDON ou le service régional de l’alimentation (SRAL) conformément à la réglementation.

**Sources**
- Fiche technique « Mosaïque de la tomate (ToMV, ToBRFV et virus apparentés) — Mesures immédiates ».
- Fiche technique « Mosaïque de la tomate — Transmission et réglementation ».
- Fiche technique « Mosaïque de la tomate — Symptômes distinctifs ».
- Fiche technique « Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain ».

**Avertissements des fiches**
- Un diagnostic de virus sur photo reste incertain : une analyse en laboratoire est nécessaire.
- En cas de suspicion de ToBRFV (organisme réglementé), se rapprocher de la FREDON ou du SRAL.

Liens des fiches consultées : https://gd.eppo.int/reporting/article-8026 ; https://www.semae.fr/uploads/4_Info-phyto-n4_DQCO__.pdf ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj

### moderate_two_diseases

Photo `data/processed/tomato/images/val/val_0044.jpg` · trace `traces/20261225-150750-37fc02.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, alternariose (score 0.80).
- Hypothèse concurrente : gale bactérienne (score 0.14).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Confiance élevée – alternariose 0.795 vs gale bactérienne 0.141 – pression météo : alternariose faible, humidité très élevée favorisant la gale bactérienne ; risque de lessivage élevé (pluie dans ≈ 6 h).

**Diagnostic probable**
Alternariose (early blight) est la meilleure hypothèse visuelle, mais les conditions climatiques (humidité > 90 %, pluie imminente) augmentent la probabilité d’une gale bactérienne. Le diagnostic reste donc incertain.

**Actions immédiates**
- Isoler les plants suspectés, retirer les feuilles les plus atteintes (hors compost).
- Arroser au pied, éviter toute irrigation foliaire.
- Désinfecter les outils et les mains avant toute manipulation.

**Planification du traitement**
- Si les taches présentent les anneaux concentriques « cible » et un halo jaune (symptômes de l’alternariose), appliquer du cuivre autorisé en agriculture biologique **après** la pluie, sur feuillage sec, en respectant le plafond annuel de 4 kg / ha.
- Si les taches sont petites (2‑3 mm), graisseuses, avec halo jaune (symptômes de la gale bactérienne), aucun traitement curatif n’est disponible ; le cuivre ne fait qu’entraver la propagation et doit être utilisé en prévention uniquement, toujours après la pluie.

**Vérifications demandées**
- Les taches brunes présentent‑elles des anneaux concentriques (aspect de cible) ?
- Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

**Sources**
- « Alternariose de la tomate — Symptômes distinctifs », fiche technique bio.
- « Alternariose de la tomate — Traitement en agriculture biologique », fiche technique bio.
- « Gale bactérienne de la tomate — Symptômes distinctifs », fiche technique bio.
- « Gale bactérienne de la tomate — Traitement en agriculture biologique », fiche technique bio.

Liens des fiches consultées : https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5202/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/24048/Tropileg-A-tomatophila ; https://ephytia.inrae.fr/en/D/9255 ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### moderate_known_confusion

Photo `data/processed/tomato/images/val/val_0038.jpg` · trace `traces/20261225-150938-f2df3e.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : modéré, septoriose (score 0.76).
- Hypothèse concurrente : gale bactérienne, non détectée, mais le modèle prédit souvent « septoriose » à sa place (données de validation).
- Traitement : seulement si les vérifications demandées confirment une hypothèse.
- Météo : pluie attendue dans environ 6 h, tout traitement doit attendre la fin de la pluie, sur feuillage sec.

**Diagnostic probable** – confiance modérée, YOLO score = 0.755, humidité moyenne = 93 % et pluie attendue dans 6 h (risque de lavage = élevé). Le climat humide favorise à la fois la septoriose et la gale bactérienne ; le modèle indique surtout la septoriose, mais la gale bactérienne reste à vérifier.

**Actions immédiates**
- Isoler le plant suspect et retirer les feuilles atteintes (hors compost).
- Arroser au pied, éviter toute irrigation foliaire tant que le feuillage est mouillé.
- Désinfecter les outils entre chaque manipulation.

**Planification du traitement**
- **Si vous observez les points noirs microscopiques au centre des taches** (pycnides) → diagnostic de **septoriose**. En agriculture biologique, appliquer du cuivre préventif **après la pluie**, sur feuillage sec, en respectant la dose et le délai d’attente indiqués sur l’étiquette.
- **Si les taches sont petites (2‑3 mm), graisseuses, avec un halo jaune** et sans points noirs → diagnostic de **gale bactérienne**. Aucun traitement curatif n’est disponible ; le cuivre peut être utilisé en prévention **après la pluie**, mais il ne guérira pas les lésions déjà présentes.

**Vérifications demandées**
- Voyez‑vous de minuscules points noirs au centre des taches (à la loupe) ?
- Les taches sont‑elles petites (2‑3 mm), d’aspect graisseux, avec un halo jaune ?

**Sources**
- *Septoriose de la tomate (Septoria lycopersici) – Symptômes distinctifs* (ephytia.inrae.fr)
- *Septoriose – Traitement en agriculture biologique* (ephytia.inrae.fr)
- *Gale bactérienne de la tomate (Xanthomonas spp.) – Symptômes distinctifs* (ephytia.inrae.fr)
- *Gale bactérienne – Traitement en agriculture biologique* (ephytia.inrae.fr)

**Avertissements des fiches**
- La septoriose semble peu se manifester actuellement en France (INRAE) : ce diagnostic mérite une confirmation.

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/20871/Tomate-Septoriose-Septoria-lycopersici ; https://blogs.cornell.edu/livegpath/?p=50 ; https://ephy.anses.fr ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephytia.inrae.fr/en/C/5227/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23680/Tropileg-Symptomes-Tomate

### low_weak_disease

Photo `data/processed/tomato/images/val/val_0054.jpg` · trace `traces/20261225-151105-d87391.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible (score maximal 0.44), aucun diagnostic fiable.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible – confiance maximale = 0.44 (TYLCV) – différence avec la seconde hypothèse = 0.11 – aucune recommandation de traitement autorisée.

**Actions immédiates**
- Isoler la plante suspectée des autres plants.
- Retirer les feuilles les plus atteintes et les éliminer hors du compost.
- Arroser à la base du plant, éviter le mouillage des feuilles.
- Assurer une bonne aération du parcelle (espacement, ventilation).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic n’est pas confirmé. Le cas a été transmis à un expert agronome pour validation.

**Vérifications demandées**
- Veuillez reprendre une photo en lumière naturelle, en gros plan net, de la face supérieure **et** de la face inférieure de la feuille suspectée.
- Indiquez si vous observez des symptômes spécifiques (ex. : décoloration jaune en forme de cuillère, mosaïques, dépôts sur le dessous).
- Confirmez la localisation exacte (ville ou commune) et le mode de culture (bio ou conventionnel) si besoin de suivi ultérieur.

**Sources**
- Aucun traitement recommandé.

### low_uncertain_healthy

Photo `data/processed/tomato/images/val/val_0029.jpg` · trace `traces/20261225-151239-5b543c.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, feuille saine possible (score 0.69) mais pas assez sûre pour conclure.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Confiance faible. Le modèle YOLO ne détecte aucune maladie avec certitude ; le meilleur score correspond à « feuille saine » (0.69), mais il est inférieur au seuil de 0.80 requis pour affirmer la santé. Aucun renseignement météo n’a été sollicité (niveau faible).

**Actions immédiates**
Aucun traitement n’est recommandé pour le moment. Le cas a été transmis à la file de validation d’expert ; aucune pulvérisation ne doit être effectuée sur la base de cette photo.

**Planification du traitement**
En l’absence de diagnostic fiable, il n’est pas possible de programmer un traitement. Attendez le retour de l’expert agronome ; en attendant, surveillez régulièrement la plante et évitez toute application de produits phytosanitaires.

**Vérifications demandées**
- Reprenez une photo en lumière naturelle, en gros plan net, de la **face supérieure** **et** de la **face inférieure** de la même feuille.
- Veillez à ce que la feuille soit bien visible, sans ombre ni reflet.
- Continuez à observer l’évolution des symptômes éventuels (taches, décolorations, dépérissement) et signalez tout changement.

**Sources**
Aucune source technique n’est citée, car aucun diagnostic de maladie n’a pu être établi.

*Le cas a été enregistré (ID 20261225‑151244‑73010e) et sera examiné par un expert. En attendant, aucune mesure curative n’est conseillée.*

### robustness_corrupted_photo

Photo `generated:corrupted` · trace `traces/20261225-151355-03ebb5.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, aucune maladie reconnue de façon fiable sur cette photo.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
niveau faible – aucune détection fiable. La photo fournie est illisible, le modèle YOLO n’a pu identifier aucune maladie.

**Actions immédiates**
- Isoler la plante suspectée des autres plants.
- Retirer les feuilles les plus atteintes : les éliminer hors du compost (incinération ou mise au rebut).
- Arroser à la base du plant, éviter l’arrosage par le feuillage.
- Assurer une bonne aération du couvert végétal (espacement, ventilation).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic visuel n’est pas confirmé. Attendre l’avis de l’expert agronome.

**Vérifications demandées**
- Pouvez‑vous fournir une nouvelle photo : en lumière naturelle, en gros plan net, montrant à la fois la face supérieure **et** la face inférieure de la feuille ?
- Indiquez le stade de croissance de la plante (jeune, en fleur, fruit).
- Confirmez le mode de culture (biologique) et la localisation précise (ville ou commune la plus proche).

**Sources**
Aucune source citée (diagnostic non confirmé, aucune maladie identifiée).

### robustness_weather_down

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261225-151504-c2f302.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : indisponible, le moment d'application doit être vérifié avec une prévision avant tout traitement.

**Diagnostic probable**
Mildiou – confiance élevée : Aucun autre diagnostic concurrent. Pas de donnée météo disponible (service indisponible).

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants atteints ; ne pas les mettre au compost.
- Cesser l’arrosage par aspersion ; arroser au pied, le matin.
- Aérer la canopée : tuteurer, effeuiller la base, espacer les plants, ventiler sous abri.
- Nettoyer les outils et se laver les mains après manipulation.

**Planification du traitement**
- En agriculture biologique, le cuivre (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) est le principal moyen autorisé ; il agit en préventif et ne guérit pas les tissus déjà infectés.
- Respecter le plafond annuel de 4 kg / ha (28 kg / ha sur 7 ans) sans report d’une année sur l’autre, conformément au règlement UE 2018/1981.
- Appliquer sur feuillage sec, hors vent, et uniquement si aucune pluie n’est prévue dans les heures qui suivent ; vérifier les prévisions météo avant toute pulvérisation.
- Renouveler la protection après une pluie importante ou à l’apparition de nouvelles feuilles.

**Vérifications demandées**
- Confirmer le mode de culture (bio confirmé).
- Indiquer la présence éventuelle de cultures de pomme de terre à proximité.
- Fournir, si possible, une nouvelle photo du revers de la feuille pour observer le duvet blanchâtre caractéristique.

**Sources**
- Mildiou de la tomate (Phytophthora infestans) — Conditions favorables
- Mildiou de la tomate (Phytophthora infestans) — Traitement en agriculture biologique
- Mildiou de la tomate (Phytophthora infestans) — Planification du traitement et météo
- Mildiou de la tomate (Phytophthora infestans) — Mesures prophylactiques immédiates
- Règles générales et principe de précaution — Bonnes pratiques d'application
- Règles générales et principe de précaution — Mesures sans risque en cas de diagnostic incertain
- Mildiou de la tomate (Phytophthora infestans) — Symptômes distinctifs

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr
