from msrcp_parser import parse_msrcp

instance = parse_msrcp('instances/MSLIB4/MSLIB_Set4_1.msrcp')

# Vérifier les prédécesseurs de quelques activités
print("Premier 15 activités et leurs prédécesseurs:")
for i in range(min(15, len(instance['activities']))):
    act = instance['activities'].get(str(i))
    if act:
        print(f"Activity {i}: preds={act.get('predecessors', [])}")

# Chercher des cycles avec une DFS limitée
print("\nChercher des cycles...")

def has_cycle(activities, max_depth=100):
    """Détecte les cycles dans le graphe de prédécesseurs."""
    for act_id in range(len(activities)):
        visited = set()
        stack = [act_id]
        depth = 0
        while stack and depth < max_depth:
            curr = stack[0]
            if curr in visited:
                return True, f"Cycle trouvé: {curr} déjà visité"
            visited.add(curr)
            preds = activities[str(curr)].get('predecessors', [])
            for pred in preds:
                if pred not in visited:
                    stack.append(pred)
            stack.pop(0)
            depth += 1
        if depth >= max_depth:
            return True, f"Max depth reached from activity {act_id}"
    return False, "Pas de cycle détecté"

has_cycle_result, msg = has_cycle(instance['activities'])
print(msg)

# Afficher un sample des successeurs/prédécesseurs
print("\nSample du graphe:")
for i in range(min(5, len(instance['activities']))):
    act = instance['activities'].get(str(i))
    if act:
        preds = act.get('predecessors', [])
        print(f"Activity {i}: {len(preds)} prédécesseurs")
        if preds:
            print(f"  Prédécesseurs: {preds[:10]}")  # Max 10
