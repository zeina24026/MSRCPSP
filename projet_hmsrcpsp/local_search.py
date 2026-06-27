"""Recherches locales polyvalentes et spécifiques (GA-LS)."""

from copy import deepcopy

from scheduler import (
    compute_fitness,
    compute_makespan,
    decode_schedule,
    evaluate_chromosome,
    resource_criticality,
)


def apply_local_searches(population, instance, config, ga):
    """Applique les recherches locales selon le cadre de l'article."""
    improved = [deepcopy(sol) for sol in population]
    problem = config['problem']

    for index, solution in enumerate(improved):
        improved[index] = li_willis_local_search(solution, instance, problem, ga)

    ra_value = instance['features'].get('resource_availability', 0.5)
    if ra_value in (0.0, 1.0):
        top_k = min(5, len(improved))
    else:
        top_k = min(10, len(improved))

    ranked = sorted(improved, key=lambda sol: sol['fitness'])
    for solution in ranked[:top_k]:
        solution = resource_based_local_search(solution, instance, problem, ga)

    ranked = sorted(improved, key=lambda sol: sol['fitness'])
    for solution in ranked[:5]:
        if problem == 'TLR':
            immediate_follower_search(solution, instance, problem, ga)
        elif problem == 'RLF':
            level_flexibility_search(solution, instance, problem, ga)
        elif problem == 'CRS':
            cost_local_search(solution, instance, problem, ga)
        elif problem in {'HRU', 'QRP'}:
            deadline_slack_search(solution, instance, problem, ga)
        elif problem == 'VAD':
            duration_variation_search(solution, instance, problem, ga)

    return improved


def _reevaluate(solution, instance, problem, ga):
    evaluate_chromosome(instance, solution, problem)
    ga.schedules_generated += 1
    return solution


def li_willis_local_search(solution, instance, problem, ga):
    """Justification gauche/droite sans modifier les affectations."""
    current = deepcopy(solution)
    schedule = current.get('schedule') or decode_schedule(instance, current, problem)
    if not schedule or len(schedule) != len(instance['activities']):
        return current

    left_shifted = _left_justify_schedule(schedule, instance)
    right_shifted = _right_justify_schedule(schedule, instance)
    candidates = []

    for candidate_schedule in (left_shifted, right_shifted):
        makespan = compute_makespan(candidate_schedule)
        fitness = compute_fitness(candidate_schedule, instance, problem)
        candidates.append((fitness, makespan, candidate_schedule))

    best_fitness, _, best_schedule = min(candidates, key=lambda item: item[0])
    if best_fitness < current['fitness']:
        current['schedule'] = best_schedule
        current['fitness'] = best_fitness
        ga.schedules_generated += 1
    return current


def _left_justify_schedule(schedule, instance):
    activities = instance['activities']
    ordered = sorted(schedule, key=lambda item: item['start'])
    updated = []

    for item in ordered:
        earliest = 0
        for pred in activities[item['activity']].get('predecessors', []):
            pred_finish = next(entry['finish'] for entry in updated if entry['activity'] == str(pred))
            earliest = max(earliest, pred_finish)
        duration = item['finish'] - item['start']
        updated.append({**item, 'start': earliest, 'finish': earliest + duration})
    return updated


def _right_justify_schedule(schedule, instance):
    left = _left_justify_schedule(schedule, instance)
    makespan = compute_makespan(left)
    reversed_items = sorted(left, key=lambda item: item['finish'], reverse=True)
    activities = instance['activities']
    updated = {item['activity']: item for item in left}

    for item in reversed_items:
        duration = item['finish'] - item['start']
        latest_finish = makespan
        act_id = item['activity']
        for succ in _successors(instance, act_id):
            if succ in updated:
                latest_finish = min(latest_finish, updated[succ]['start'])
        finish = latest_finish
        start = max(0, finish - duration)
        for pred in activities[act_id].get('predecessors', []):
            start = max(start, updated[str(pred)]['finish'])
        updated[act_id] = {**item, 'start': start, 'finish': start + duration}

    return sorted(updated.values(), key=lambda item: (item['start'], item['activity']))


def _successors(instance, act_id):
    successors = []
    for candidate_id, activity in instance['activities'].items():
        if int(act_id) in activity.get('predecessors', []):
            successors.append(candidate_id)
    return successors


def resource_based_local_search(solution, instance, problem, ga):
    current = deepcopy(solution)
    schedule = current.get('schedule')
    if not schedule:
        return current

    activities = instance['activities']
    resources = {res['id']: res for res in instance['resources']}

    for item in schedule:
        act_id = item['activity']
        if not activities[act_id].get('requirements'):
            continue
        busy = {rid for other in schedule if other['activity'] != act_id for rid in other['resources']}
        available = [rid for rid in resources if rid not in busy]
        if not available:
            continue

        replacement = min(available, key=lambda rid: resource_criticality(resources[rid], instance))
        if replacement not in item['resources']:
            trial = deepcopy(current)
            trial['schedule'] = deepcopy(schedule)
            for entry in trial['schedule']:
                if entry['activity'] == act_id and replacement in available:
                    entry['resources'] = [replacement]
            _reevaluate(trial, instance, problem, ga)
            if trial['fitness'] < current['fitness']:
                current = trial
    return current


def immediate_follower_search(solution, instance, problem, ga):
    current = deepcopy(solution)
    schedule = current.get('schedule')
    if not schedule:
        return current

    makespan = compute_makespan(schedule)
    critical = [item for item in schedule if item['finish'] == makespan]
    for item in critical:
        followers = [
            other for other in schedule
            if other['start'] == item['finish'] and int(other['activity']) not in instance['activities'][item['activity']].get('predecessors', [])
        ]
        for follower in followers:
            overlap = set(item['resources']) & set(follower['resources'])
            if not overlap:
                continue
            trial = deepcopy(current)
            trial['activity_list'] = current['activity_list'][:]
            if follower['activity'] in trial['activity_list']:
                trial['activity_list'].remove(follower['activity'])
                insert_at = trial['activity_list'].index(item['activity'])
                trial['activity_list'].insert(insert_at, follower['activity'])
            _reevaluate(trial, instance, problem, ga)
            if trial['fitness'] < current['fitness']:
                current = trial
    return current


def level_flexibility_search(solution, instance, problem, ga):
    return resource_based_local_search(solution, instance, problem, ga)


def cost_local_search(solution, instance, problem, ga):
    current = deepcopy(solution)
    schedule = current.get('schedule')
    if not schedule:
        return current

    usage_count = {}
    for item in schedule:
        for rid in item['resources']:
            usage_count[rid] = usage_count.get(rid, 0) + 1

    if not usage_count:
        return current

    least_used = min(usage_count, key=usage_count.get)
    trial = deepcopy(current)
    trial['priority_rule_list'] = [1] * len(trial['priority_rule_list'])
    _reevaluate(trial, instance, problem, ga)
    if trial['fitness'] < current['fitness']:
        current = trial
    return current


def deadline_slack_search(solution, instance, problem, ga):
    current = deepcopy(solution)
    schedule = current.get('schedule')
    if not schedule:
        return current

    trial = deepcopy(current)
    trial['priority_rule_list'] = [2] * len(trial['priority_rule_list'])
    _reevaluate(trial, instance, problem, ga)
    if trial['fitness'] < current['fitness']:
        current = trial
    return current


def quality_rework_search(solution, instance, problem, ga):
    return deadline_slack_search(solution, instance, problem, ga)


def duration_variation_search(solution, instance, problem, ga):
    return level_flexibility_search(solution, instance, problem, ga)
