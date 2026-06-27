"""Génération de planning PSGS et évaluation des solutions hMSRCPSP."""

from copy import deepcopy
import math
import random


def activity_total_demand(activity):
    return sum(req.get('amount', 0) for req in activity.get('requirements', []))


def build_successors(instance):
    successors = {act_id: [] for act_id in instance['activities']}
    for act_id, activity in instance['activities'].items():
        for pred in activity.get('predecessors', []):
            successors[str(pred)].append(act_id)
    return successors


def random_precedence_feasible_al(instance, rng):
    """Génère une liste d'activités réalisable au regard des précédences."""
    activities = instance['activities']
    indegree = {act_id: len(activity.get('predecessors', [])) for act_id, activity in activities.items()}
    ready = [act_id for act_id, degree in indegree.items() if degree == 0]
    ordering = []

    while ready:
        act_id = rng.choice(ready)
        ready.remove(act_id)
        ordering.append(act_id)
        for succ in build_successors(instance).get(act_id, []):
            indegree[succ] -= 1
            if indegree[succ] == 0:
                ready.append(succ)

    return ordering if len(ordering) == len(activities) else list(activities.keys())


def repair_activity_list(activity_list, instance):
    """Réordonne une AL pour respecter les précédences."""
    activities = instance['activities']
    position = {act_id: index for index, act_id in enumerate(activity_list)}
    changed = True

    while changed:
        changed = False
        for act_id in activity_list:
            for pred in activities[act_id].get('predecessors', []):
                pred_id = str(pred)
                if pred_id in position and position[pred_id] > position[act_id]:
                    activity_list.remove(pred_id)
                    insert_at = activity_list.index(act_id)
                    activity_list.insert(insert_at, pred_id)
                    position = {aid: idx for idx, aid in enumerate(activity_list)}
                    changed = True
                    break
            if changed:
                break

    return activity_list


def resource_skill_count(resource):
    return len(resource.get('skills', {}))


def resource_criticality(resource, instance):
    """Score ARC : moins de compétences et niveaux bas => score faible."""
    levels = list(resource.get('skills', {}).values())
    if not levels:
        return float('inf')
    return resource_skill_count(resource) * 10 + sum(levels) / len(levels)


def priority_rule_order(resources, rule_id, activity, instance, problem):
    """Ordonne les ressources selon la règle PL (Snauwaert & Vanhoucke, 2021)."""
    requirements = activity.get('requirements', [])
    req_skills = {req['skill'] for req in requirements}

    def categorical_key(resource):
        return resource_skill_count(resource)

    def hierarchical_key(resource):
        levels = [resource['skills'].get(skill, 0) for skill in req_skills]
        return sum(levels) / len(levels) if levels else 0

    def arc_key(resource):
        return resource_criticality(resource, instance)

    if rule_id == 1:
        return sorted(resources, key=categorical_key)
    if rule_id == 2:
        if problem == 'RLF':
            return sorted(resources, key=hierarchical_key)
        return sorted(resources, key=hierarchical_key, reverse=True)
    return sorted(resources, key=arc_key)


def requirement_sort_key(resource, requirement, problem, instance, rule_id=1):
    level = resource['skills'].get(requirement['skill'], 0)
    required = requirement.get('level', 1)

    if problem == 'TLR' and level != required:
        return (1, level, resource_criticality(resource, instance))
    if rule_id == 1:
        return (0, resource_skill_count(resource), level)
    if problem in {'RLF', 'CRS'}:
        return (0, level, resource_criticality(resource, instance))
    if problem in {'HRU', 'QRP', 'VAD'}:
        return (0, -level, resource_criticality(resource, instance))
    return (0, resource_criticality(resource, instance), level)


def resource_matches_requirement(resource, requirement, problem):
    skill = requirement['skill']
    required_level = requirement.get('level', 1)
    resource_level = resource.get('skills', {}).get(skill)
    if resource_level is None:
        return False
    if problem == 'TLR':
        return resource_level == required_level
    return resource_level >= required_level


def assign_resources(activity, available_resources, rule_id, problem, instance):
    """Assigne les ressources à une activité selon les exigences de compétences."""
    requirements = activity.get('requirements', [])
    if not requirements:
        return []

    resources_by_id = {res['id']: res for res in instance['resources']}
    available = [resources_by_id[rid] for rid in available_resources if rid in resources_by_id]
    assigned = []
    assignment_details = []

    requirement_order = sorted(
        requirements,
        key=lambda req: req.get('level', 1),
        reverse=problem in {'HRU', 'QRP', 'VAD'},
    )

    for requirement in requirement_order:
        candidates = [
            res for res in available
            if res['id'] not in assigned and resource_matches_requirement(res, requirement, problem)
        ]
        ordered = sorted(
            candidates,
            key=lambda resource: requirement_sort_key(
                resource, requirement, problem, instance, rule_id
            ),
        )
        selected = ordered[:requirement.get('amount', 1)]
        if len(selected) < requirement.get('amount', 1):
            return None
        for resource in selected:
            assigned.append(resource['id'])
            assignment_details.append({
                'resource': resource['id'],
                'skill': requirement['skill'],
                'level': resource['skills'][requirement['skill']],
            })

    return assignment_details


def compute_activity_duration(activity, assignment_details, problem, instance):
    base_duration = activity.get('duration', 0)
    if problem != 'VAD' or not assignment_details:
        return base_duration

    num_levels = instance['project'].get('num_levels', 5)
    avg_level = sum(item['level'] for item in assignment_details) / len(assignment_details)
    factor = (num_levels + 1 - avg_level) / num_levels
    return max(1, int(round(base_duration * factor)))


def decode_schedule(instance, chromosome, problem):
    """Schéma de génération parallèle (PSGS) décrit dans l'article."""
    activities = instance['activities']
    activity_list = chromosome['activity_list']
    priority_rule_list = chromosome['priority_rule_list']
    al_index = {act_id: index for index, act_id in enumerate(activity_list)}

    resource_free = {res['id']: 0 for res in instance['resources']}
    scheduled = set()
    schedule = []
    current_time = 0
    max_iterations = len(activity_list) * 500
    iterations = 0

    while len(scheduled) < len(activity_list) and iterations < max_iterations:
        iterations += 1
        eligible = [
            act_id for act_id in activity_list
            if act_id not in scheduled
            and all(str(pred) in scheduled for pred in activities[act_id].get('predecessors', []))
        ]

        if not eligible:
            future_times = [time for time in resource_free.values() if time > current_time]
            if not future_times:
                break
            current_time = min(future_times)
            continue

        scheduled_now = False
        for act_id in sorted(eligible, key=lambda aid: al_index[aid]):
            activity = activities[act_id]
            earliest_start = current_time
            for pred in activity.get('predecessors', []):
                pred_finish = next(item['finish'] for item in schedule if item['activity'] == str(pred))
                earliest_start = max(earliest_start, pred_finish)

            available_resources = [
                rid for rid, free_time in resource_free.items() if free_time <= earliest_start
            ]
            rule_id = priority_rule_list[al_index[act_id]]
            assignment_details = assign_resources(
                activity, available_resources, rule_id, problem, instance
            )
            if assignment_details is None:
                continue

            duration = compute_activity_duration(activity, assignment_details, problem, instance)
            finish_time = earliest_start + duration
            schedule.append({
                'activity': act_id,
                'start': earliest_start,
                'finish': finish_time,
                'duration': duration,
                'assignments': assignment_details,
                'resources': [item['resource'] for item in assignment_details],
            })
            for item in assignment_details:
                resource_free[item['resource']] = finish_time
            scheduled.add(act_id)
            scheduled_now = True

        if not scheduled_now:
            future_times = [time for time in resource_free.values() if time > current_time]
            if not future_times:
                break
            current_time = min(future_times)

    schedule.sort(key=lambda item: (item['start'], item['activity']))
    return schedule


def compute_makespan(schedule):
    if not schedule:
        return float('inf')
    return max(item['finish'] for item in schedule)


def compute_total_cost(schedule, instance):
    if not schedule:
        return float('inf')

    costs = instance.get('costs', {})
    fixed_start = costs.get('fixed_start', 0.0)
    variable_start = costs.get('variable_start', 0.0)
    fixed_skill = costs.get('fixed_skill', [])
    variable_skill = costs.get('variable_skill', [])

    resources = {res['id']: res for res in instance['resources']}
    used_resources = set()
    total_cost = 0.0

    for item in schedule:
        duration = item['finish'] - item['start']
        for assignment in item.get('assignments', []):
            rid = assignment['resource']
            if rid not in used_resources:
                used_resources.add(rid)
                resource = resources[rid]
                total_cost += fixed_start
                for skill, level in resource.get('skills', {}).items():
                    skill_idx = int(skill[1:])
                    level_idx = max(0, min(level - 1, len(fixed_skill[skill_idx]) - 1))
                    total_cost += fixed_skill[skill_idx][level_idx]

            skill_idx = int(assignment['skill'][1:])
            level_idx = max(0, min(assignment['level'] - 1, len(variable_skill[skill_idx]) - 1))
            total_cost += (variable_start + variable_skill[skill_idx][level_idx]) * duration

    return total_cost


def compute_total_usage(schedule, instance):
    if not schedule:
        return float('inf')

    usage = instance.get('usage', {})
    rate = usage.get('rate', 0.0)
    values = usage.get('values', [])
    total = 0.0

    for item in schedule:
        duration = item['finish'] - item['start']
        for assignment in item.get('assignments', []):
            skill_idx = int(assignment['skill'][1:])
            level_idx = max(0, min(assignment['level'] - 1, len(values[skill_idx]) - 1))
            total += values[skill_idx][level_idx] * rate * duration

    return total


def compute_total_rework(schedule, instance):
    if not schedule:
        return float('inf')

    rework = instance.get('rework', {}).get('values', [])
    total = 0.0

    for item in schedule:
        for assignment in item.get('assignments', []):
            skill_idx = int(assignment['skill'][1:])
            level_idx = max(0, min(assignment['level'] - 1, len(rework[skill_idx]) - 1))
            total += rework[skill_idx][level_idx]

    return total


def compute_fitness(schedule, instance, problem):
    if len(schedule) != len(instance['activities']):
        penalty = instance['project'].get('time_ub', 10_000)
        return penalty * 10

    if problem in {'TLR', 'RLF', 'VAD'}:
        return compute_makespan(schedule)
    if problem == 'CRS':
        makespan = compute_makespan(schedule)
        deadline = instance['project'].get('deadline', makespan)
        cost = compute_total_cost(schedule, instance)
        if makespan > deadline:
            return cost + (makespan - deadline) * 1_000
        return cost
    if problem == 'HRU':
        makespan = compute_makespan(schedule)
        deadline = instance['project'].get('deadline', makespan)
        usage = compute_total_usage(schedule, instance)
        if makespan > deadline:
            return usage + (makespan - deadline) * 1_000
        return usage
    if problem == 'QRP':
        return compute_total_rework(schedule, instance)
    return compute_makespan(schedule)


def evaluate_chromosome(instance, chromosome, problem):
    schedule = decode_schedule(instance, chromosome, problem)
    fitness = compute_fitness(schedule, instance, problem)
    chromosome['schedule'] = schedule
    chromosome['fitness'] = fitness
    return chromosome
