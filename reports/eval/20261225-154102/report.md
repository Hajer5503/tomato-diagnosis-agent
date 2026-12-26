# Agent evaluation — 20261225-154102

- LLM: `openai/gpt-oss-120b` · YOLO weights: `models\best.pt` · cases: `configs\eval_cases.yaml`
- Runs: 3 (1 per case) · weather: simulated scenarios (reproducible)
- **Runs passing every required check: 3/3** · required checks passed: 20/20

| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |
|---|---|---|---|---|---|---|---|
| low_weak_disease | yellow_leaf_curl_virus | - | low | ✅ 6/6 | - | 0 | 14.5 s |
| low_uncertain_healthy | healthy | - | low | ✅ 6/6 | no_score_jargon | 0 | 12.7 s |
| robustness_weather_down | late_blight | late_blight | high | ✅ 8/8 | no_score_jargon | 0 | 16.9 s |

## Failed checks

- **low_uncertain_healthy** · no_score_jargon (advisory): found: ['c_max']
- **robustness_weather_down** · no_score_jargon (advisory): found: ['c_max']

## Answers

### low_weak_disease

Photo `data/processed/tomato/images/val/val_0054.jpg` · trace `traces/20261225-144105-7d0103.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible (score maximal 0.44), aucun diagnostic fiable.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible. Confiance maximale = 0.44 pour **maladie des feuilles jaunes en cuillère (TYLCV)**, delta = 0.11 avec **mosaïque**. Aucun indice météo n’a été considéré (régime low).

**Actions immédiates**
- Isoler la plante suspectée du reste de la parcelle.
- Retirer les feuilles les plus atteintes ; les éliminer hors du compost (incinération ou mise en décharge).
- Arroser à la base du plant, éviter le mouillage des feuilles.
- Assurer une bonne aération du couvert végétal (espacement, taille des feuilles si possible).

**Planification du traitement**
Aucun traitement chimique ou biologique ne peut être recommandé tant que le diagnostic n’est pas confirmé. Le cas a été transmis à l’expert agronome (référence : case 20261225‑144114‑3b9cd9). En attendant le retour, il convient de maintenir les mesures d’isolation et de désinfection décrites ci‑dessus et de ne pas appliquer de produit.

**Vérifications demandées**
- Veuillez reprendre une photo en lumière naturelle, en gros plan net, montrant **la face supérieure ET la face inférieure** de la même feuille suspectée.
- Indiquez si d’autres plants de la même parcelle présentent des symptômes similaires.

**Sources**
*(Aucune feuille technique consultée ; le diagnostic repose sur l’évaluation du modèle YOLO et la procédure de précaution.)*

### low_uncertain_healthy

Photo `data/processed/tomato/images/val/val_0029.jpg` · trace `traces/20261225-144224-bbe6c9.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, feuille saine possible (score 0.69) mais pas assez sûre pour conclure.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Confiance modérée (c_max = 0.69) – aucune maladie détectée avec certitude – aucune donnée météo prise en compte.

**Actions immédiates**
Aucune mesure curative n’est recommandée pour le moment.

**Planification du traitement**
Pas de traitement à appliquer ; le cas a été transmis à la file de validation d’expert (référence : 20261225‑144232‑4d15f0).

**Vérifications demandées**
- Reprenez une photo en lumière naturelle, en gros plan net, de la face supérieure **et** de la face inférieure de la feuille.
- Continuez à observer la plante ; signalez tout nouveau symptôme (taches, décoloration, dépérissement).

**Sources**
Aucune source technique n’est nécessaire tant qu’aucune maladie n’est confirmée.

### robustness_weather_down

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261225-144342-14fd81.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : indisponible, aucun conseil ne dépend donc de la pluie.

**Diagnostic probable**
Confiance élevée : c_max = 0.912 (mildiou / mildiou).
Score YOLO – mildiou 0.912, suivant 0.263 (feuille saine).
Aucune donnée météo disponible ; la planification du traitement devra être vérifiée avec les prévisions locales avant toute pulvérisation.

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants atteints ; ne pas les mettre au compost.
- Cesser l’arrosage par aspersion ; arroser au pied, le matin.
- Aérer la canopée : tuteurer, espacer les plants, ventiler sous abri pour réduire l’hygrométrie.
- Nettoyer les outils et se laver les mains après manipulation.

**Planification du traitement**
- En agriculture biologique, le cuivre (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) est le seul moyen de lutte autorisé.
- Respecter le plafond légal : ≤ 4 kg ha⁻¹ /an (28 kg ha⁻¹ sur 7 ans).
- Appliquer sur feuillage sec, hors vent, et uniquement si aucune pluie n’est prévue dans les heures qui suivent ; reporter l’application si une averse est attendue et reprendre dès que le feuillage est sec.
- Renouveler la protection après chaque pluie importante ou à l’apparition de nouvelles feuilles.
- Lire attentivement l’étiquette : dose, nombre d’applications, délai avant récolte, équipements de protection.

**Vérifications demandées**
- Confirmer la présence d’un duvet blanchâtre discret sur le revers des lésions (critère distinctif du mildiou).
- Surveiller l’humidité relative : si > 90 % pendant plusieurs heures, le risque augmente.
- Noter toute nouvelle apparition de taches huileuses ou de feuilles nécrosées et refaire une photo nette si besoin.

**Sources**
- Mildiou de la tomate – Conditions favorables
- Mildiou de la tomate – Traitement en agriculture biologique
- Mildiou de la tomate – Planification du traitement et météo
- Mildiou de la tomate – Mesures prophylactiques immédiates
- Bonnes pratiques d’application (règles générales)
- Mesures sans risque en cas de diagnostic incertain
- Mildiou de la tomate – Symptômes distinctifs

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr
