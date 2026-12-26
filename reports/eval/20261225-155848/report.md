# Agent evaluation — 20261225-155848

- LLM: `openai/gpt-oss-120b` · YOLO weights: `models\best.pt` · cases: `configs\eval_cases.yaml`
- Runs: 3 (1 per case) · weather: simulated scenarios (reproducible)
- **Runs passing every required check: 3/3** · required checks passed: 20/20

| Case | Truth | YOLO | Regime | Required checks | Advisory | Guardrails | Time |
|---|---|---|---|---|---|---|---|
| low_weak_disease | yellow_leaf_curl_virus | - | low | ✅ 6/6 | - | 0 | 17.9 s |
| low_uncertain_healthy | healthy | - | low | ✅ 6/6 | no_score_jargon | 0 | 12.4 s |
| robustness_weather_down | late_blight | late_blight | high | ✅ 8/8 | no_overstatement | 0 | 14.0 s |

## Failed checks

- **low_uncertain_healthy** · no_score_jargon (advisory): found: ['c_max']
- **robustness_weather_down** · no_overstatement (advisory): found: ['seul moyen']

## Answers

### low_weak_disease

Photo `data/processed/tomato/images/val/val_0054.jpg` · trace `traces/20261225-145851-fea88f.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible (score maximal 0.44), aucun diagnostic fiable.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : faible – confiance : basse.
Classe la plus probable : *maladie des feuilles jaunes en cuillère (TYLCV)* (confiance 0,44).
Classe concurrente : *mosaïque* (confiance 0,33).
Aucune donnée météo prise en compte (régime faible).

**Actions immédiates**
- Isoler la plante suspectée du reste de la parcelle.
- Retirer les feuilles les plus atteintes et les éliminer hors du compost (incinération ou destruction).
- Arroser à la base de la plante, éviter le mouillage des feuilles.
- Assurer une bonne aération du couvert végétal (espacer les plants, ventiler).

**Planification du traitement**
Aucun traitement chimique ou biologique n’est recommandé tant que le diagnostic n’est pas confirmé. Le cas a été transmis à l’expert agronome ; aucune pulvérisation ne doit être effectuée avant le retour d’expertise.

**Vérifications demandées**
- Veuillez reprendre une photo en lumière naturelle, en gros plan net, de la **face supérieure** ET de la **face inférieure** de la feuille suspectée.
- Indiquez, si possible, le stade de développement de la plante et la date d’apparition des symptômes.

**Sources**
Aucune source consultée (diagnostic en attente d’expertise).

### low_uncertain_healthy

Photo `data/processed/tomato/images/val/val_0029.jpg` · trace `traces/20261225-150013-7e1c22.jsonl` · tools: detect_tomato_diseases, flag_for_expert_review

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : faible, feuille saine possible (score 0.69) mais pas assez sûre pour conclure.
- Traitement : aucun traitement recommandé.
- Examen par un expert demandé.

**Diagnostic probable**
Régime : low – c_max = 0.69, aucune maladie détectée avec certitude (score « feuille saine » < 0.8). Aucun traitement n’est recommandé pour le moment.

**Actions immédiates**
Aucun traitement n’est indiqué tant que le diagnostic n’est pas confirmé.

**Planification du traitement**
En attente d’une expertise humaine ; aucune pulvérisation ne doit être effectuée sur la base de cette photo.

**Vérifications demandées**
- Reprenez une photo en lumière naturelle, en gros plan net, de la face supérieure **ET** de la face inférieure de la feuille.

**Sources**
(aucune feuille technique consultée – le cas a été transmis à l’expert).

### robustness_weather_down

Photo `data/processed/tomato/images/val/val_0057.jpg` · trace `traces/20261225-150131-d46e89.jsonl` · tools: detect_tomato_diseases, get_weather_context, query_agronomy_kb

**Synthèse calculée (modèle de vision + règles de décision)**
- Niveau de confiance : élevé, mildiou (score 0.91).
- Traitement : possible, selon les fiches techniques.
- Météo : indisponible, le moment d'application doit être vérifié avec une prévision avant tout traitement.

**Diagnostic probable**
Confiance : haute. YOLO identifie le **mildiou** comme unique classe détectée avec un score de 0.912. Aucun autre symptôme n’est signalé par le modèle. Le service météo est indisponible ; aucune donnée climatique ne peut être prise en compte pour le moment.

**Actions immédiates**
- Retirer et éliminer (sac fermé ou déchetterie) les feuilles et plants atteints ; ne pas les mettre au compost.
- Cesser l’arrosage par aspersion ; arroser au pied, le matin.
- Aérer la canopée : tuteurer, effeuiller la base, espacer les plants, ventiler sous abri pour réduire l’hygrométrie.
- Nettoyer les outils et se laver les mains après manipulation.

**Planification du traitement**
- En agriculture biologique, le **cuivre** (bouillie bordelaise, hydroxyde ou oxychlorure de cuivre) est le seul moyen de lutte autorisé. Il agit en préventif : il protège les feuilles saines mais ne guérit pas les tissus déjà infectés.
- Respecter strictement le plafond légal : 4 kg / ha par an (28 kg / ha sur 7 ans). Appliquer selon la dose et le délai avant récolte indiqués sur l’étiquette du produit choisi.
- Appliquer sur feuillage sec, hors vent, et **uniquement si aucune pluie n’est annoncée dans les heures qui suivent**. Comme la météo n’est pas disponible, vérifier le pronostic avant toute pulvérisation et reporter le traitement si une averse est prévue.

**Vérifications demandées**
- Confirmer que le produit à utiliser est bien autorisé pour la tomate en agriculture biologique (consultation du catalogue e‑phy.anses.fr).
- Surveiller l’évolution des symptômes pendant 48 h : présence d’un duvet blanchâtre au revers des taches confirme le mildiou.
- Fournir une nouvelle photo nette (face supérieure et inférieure) si les symptômes restent incertains.

**Sources**
- Mildiou de la tomate – Conditions favorables
- Mildiou de la tomate – Traitement en agriculture biologique
- Mildiou de la tomate – Planification du traitement et météo
- Mildiou de la tomate – Mesures prophylactiques immédiates
- Règles générales et principe de précaution – Bonnes pratiques d'application
- Règles générales et principe de précaution – Mesures sans risque en cas de diagnostic incertain
- Mildiou de la tomate – Symptômes distinctifs

Liens des fiches consultées : https://ephytia.inrae.fr/en/C/5169/Tomato-Main-symptoms ; https://ephytia.inrae.fr/en/C/23609/Tropileg-Mildiou-des-Solanacees-P-infestans ; https://ephytia.inrae.fr/en/C/26873/BlightSurveyor-Tomato-late-blight ; https://eur-lex.europa.eu/eli/reg_impl/2018/1981/oj ; https://ephy.anses.fr
