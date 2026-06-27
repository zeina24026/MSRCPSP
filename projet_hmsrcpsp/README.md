# projet_hmsrcpsp — GA-LS pour hMSRCPSP

Implémentation du cadre **GA-LS** décrit dans :

> Snauwaert, J., & Vanhoucke, M. (2025). *A solution framework for multi-skilled project scheduling problems with hierarchical skills.* Journal of Scheduling, 28, 289–310.

## Variantes supportées

| Code | Problème | Objectif |
|------|----------|----------|
| **TLR** | Task-Level Restriction | Makespan |
| **RLF** | Resource-Level Flexibility | Makespan |
| **CRS** | Costs of Resource Skills | Coût total (avec deadline) |
| **HRU** | Heterogeneous Resource Usage | Coût d'usage |
| **QRP** | Quality as Rework Probability | Probabilité de rework |
| **VAD** | Variable Activity Duration | Makespan (durées variables) |

## Structure

| Fichier | Rôle |
|---------|------|
| `main.py` | CLI (instance unique ou batch MSLIB4) |
| `msrcp_parser.py` | Parser format `.msrcp` (MSLIB) |
| `scheduler.py` | PSGS, règles de priorité PL, fonctions objectif |
| `genetic_algorithm.py` | GA-LS (population 75, budget 15 000 plannings) |
| `local_search.py` | Recherches locales polyvalentes et spécifiques |
| `config.py` | Paramètres par variante |
| `problem_instances.py` | Chargement des instances |
| `utils.py` | Export JSON et résumés |

## Représentation (article §4)

- **AL** : liste d'activités réalisable au regard des précédences
- **PL** : règle de priorité d'affectation (1=categorical, 2=hierarchical, 3=ARC) par activité
- **PSGS** : schéma de génération parallèle avec incrémentation temporelle
- **Croisement AL** : low demand range crossover
- **Croisement PL** : 2-points aléatoire
- **Mutation** : swap (AL) ; swap ou modify (PL)

## Installation

```bash
cd projet_hmsrcpsp
pip install -r requirements.txt
```

## Exécution

### Instance unique (MSLIB4)

```bash
python main.py --problem TLR --instance instances/MSLIB4/MSLIB_Set4_1.msrcp --output results/result.json
```

### Mode rapide (tests)

```bash
python main.py --problem TLR --instance instances/MSLIB4/MSLIB_Set4_1.msrcp --quick
```

### Batch MSLIB4

```bash
python main.py --problem TLR --batch instances/MSLIB4 --limit 10 --output results/batch.json --quick
```

Sans `--limit`, toutes les instances du dossier sont traitées (~5 000 pour MSLIB4).

## Paramètres par défaut (article)

| Paramètre | Valeur |
|-----------|--------|
| Population | 75 |
| Budget | 15 000 plannings générés |
| Taux de croisement | 0.8 |
| Taux de mutation | 0.2 |
| Élitisme | 2 meilleures solutions |

Le mode `--quick` utilise population=20 et budget=500 pour des tests rapides.

## Jeu de données

Les instances **MSLIB4** (32 activités, instances difficiles) sont dans `instances/MSLIB4/`.

Référence : [MSRCPSP benchmark UGent](https://www.projectmanagement.ugent.be/research/project_scheduling/MSRCPSP)
