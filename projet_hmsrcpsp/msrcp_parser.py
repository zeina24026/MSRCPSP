"""Parser pour le format MSLIB .msrcp (Snauwaert & Vanhoucke, 2022/2023)."""

import re


def _non_empty_lines(filepath):
    with open(filepath, 'r', encoding='utf-8') as handle:
        return [line.strip() for line in handle if line.strip()]


def _find_section(lines, marker):
    for index, line in enumerate(lines):
        if marker in line:
            return index
    return None


def _read_int_rows(lines, start, count):
    rows = []
    index = start + 1
    while len(rows) < count and index < len(lines):
        line = lines[index]
        if line.startswith('\\*'):
            break
        rows.append(list(map(int, line.split())))
        index += 1
    return rows, index


def _read_float_rows(lines, start, count):
    rows = []
    index = start + 1
    while len(rows) < count and index < len(lines):
        line = lines[index]
        if line.startswith('\\*'):
            break
        rows.append(list(map(float, line.split())))
        index += 1
    return rows, index


def parse_msrcp(filepath):
    """Charge une instance .msrcp et la normalise en structure interne."""
    lines = _non_empty_lines(filepath)

    project_start = _find_section(lines, '* Project Module *')
    if project_start is None:
        raise ValueError('Section Project Module introuvable.')

    header = list(map(int, lines[project_start + 1].split()))
    num_activities, num_resources, num_skills, num_levels = header
    deadline = int(lines[project_start + 2])
    time_ub = int(lines[project_start + 3])

    activities = {}
    successors_by_act = {}
    line_idx = project_start + 4
    for act_id in range(num_activities):
        parts = list(map(int, lines[line_idx].split()))
        line_idx += 1
        duration = parts[0]
        num_successors = parts[1]
        successors = [value - 1 for value in parts[2:2 + num_successors]]
        successors_by_act[act_id] = successors
        activities[str(act_id)] = {
            'id': act_id,
            'duration': duration,
            'predecessors': [],
            'requirements': [],
        }

    for act_id, successors in successors_by_act.items():
        for succ in successors:
            activities[str(succ)]['predecessors'].append(act_id)

    workforce_start = _find_section(lines, '* Workforce Module *')
    if workforce_start is None:
        raise ValueError('Section Workforce Module introuvable.')

    resources = []
    wf_rows, _ = _read_int_rows(lines, workforce_start, num_resources)
    for res_id, row in enumerate(wf_rows):
        resources.append({
            'id': f'R{res_id}',
            'availability': row[0] if row else 1,
            'skills': {},
        })

    skill_levels_start = _find_section(lines, '* Workforce Module with Skill Levels *')
    if skill_levels_start is not None:
        level_rows, _ = _read_int_rows(lines, skill_levels_start, num_resources)
        for res_id, row in enumerate(level_rows):
            for skill_id, level in enumerate(row):
                if level > 0:
                    skill_name = f'S{skill_id}'
                    resources[res_id]['skills'][skill_name] = level

    skills = sorted({skill for res in resources for skill in res['skills']})

    skill_rows = [[0] * num_skills for _ in range(num_activities)]
    skill_req_start = _find_section(lines, '* Skill Requirements Module *')
    if skill_req_start is not None:
        skill_rows, _ = _read_int_rows(lines, skill_req_start, num_activities)
        for act_id, row in enumerate(skill_rows):
            requirements = []
            for skill_id, amount in enumerate(row):
                if amount > 0:
                    requirements.append({
                        'skill': f'S{skill_id}',
                        'amount': amount,
                        'level': 1,
                    })
            activities[str(act_id)]['requirements'] = requirements

    level_req_start = _find_section(lines, '* Skill Level Requirements Module *')
    if level_req_start is not None:
        index = level_req_start + 1
        act_id = 0
        while act_id < num_activities and index < len(lines):
            line = lines[index]
            if line.startswith('\\*'):
                break
            index += 1
            if line == '-1':
                act_id += 1
                continue

            level_values = list(map(int, line.split()))
            expanded = []
            level_index = 0
            for skill_id, amount in enumerate(skill_rows[act_id]):
                if amount <= 0:
                    continue
                for _ in range(amount):
                    level = level_values[level_index]
                    level_index += 1
                    expanded.append({
                        'skill': f'S{skill_id}',
                        'amount': 1,
                        'level': level,
                    })
            activities[str(act_id)]['requirements'] = expanded
            act_id += 1

    instance = {
        'activities': activities,
        'resources': resources,
        'skills': skills,
        'project': {
            'num_activities': num_activities,
            'num_resources': num_resources,
            'num_skills': num_skills,
            'num_levels': num_levels,
            'deadline': deadline,
            'time_ub': time_ub,
        },
        'costs': {},
        'usage': {},
        'rework': {},
    }

    cost_start = _find_section(lines, '* Cost Module *')
    if cost_start is not None:
        fixed_start, variable_start = map(float, lines[cost_start + 1].split())
        fixed_skill = []
        variable_skill = []
        index = cost_start + 2
        for _ in range(num_skills):
            fixed_skill.append(list(map(float, lines[index].split())))
            index += 1
        for _ in range(num_skills):
            variable_skill.append(list(map(float, lines[index].split())))
            index += 1
        instance['costs'] = {
            'fixed_start': fixed_start,
            'variable_start': variable_start,
            'fixed_skill': fixed_skill,
            'variable_skill': variable_skill,
        }

    usage_start = _find_section(lines, '* Common Resource Usage Module *')
    if usage_start is not None:
        usage_rate = float(lines[usage_start + 1])
        usage_values = []
        index = usage_start + 2
        for _ in range(num_skills):
            usage_values.append(list(map(float, lines[index].split())))
            index += 1
        instance['usage'] = {
            'rate': usage_rate,
            'values': usage_values,
        }

    rework_start = _find_section(lines, '* Rework Module *')
    if rework_start is not None:
        rework_values = []
        index = rework_start + 1
        for _ in range(num_skills):
            rework_values.append(list(map(float, lines[index].split())))
            index += 1
        instance['rework'] = {'values': rework_values}

    instance['features'] = compute_instance_features(instance)
    return instance


def compute_instance_features(instance):
    """Calcule les indicateurs réseau/ressource/compétence de l'instance."""
    activities = instance['activities']
    resources = instance['resources']
    skills = instance['skills']

    num_activities = len(activities)
    num_resources = len(resources)
    num_skills = len(skills)
    num_levels = instance['project'].get('num_levels', 1)

    num_precedences = sum(len(act.get('predecessors', [])) for act in activities.values())
    if num_activities > 1:
        max_edges = num_activities * (num_activities - 1) // 2
        graph_density = num_precedences / max_edges if max_edges > 0 else 0.0
    else:
        graph_density = 0.0

    def compute_depth(act_id, memo=None):
        if memo is None:
            memo = {}
        act_key = str(act_id)
        if act_key in memo:
            return memo[act_key]
        preds = activities[act_key].get('predecessors', [])
        depth = 1 if not preds else 1 + max(compute_depth(pred, memo) for pred in preds)
        memo[act_key] = depth
        return depth

    critical_path_length = max(compute_depth(act_id) for act_id in activities) if activities else 0

    skills_per_resource = [len(res.get('skills', {})) for res in resources]
    avg_skills_per_resource = (
        sum(skills_per_resource) / num_resources if num_resources > 0 else 0.0
    )

    flexibility_per_activity = {}
    for act_id, act in activities.items():
        capable = 0
        for req in act.get('requirements', []):
            skill = req['skill']
            level = req.get('level', 1)
            for res in resources:
                res_level = res.get('skills', {}).get(skill)
                if res_level is not None and res_level >= level:
                    capable += 1
        flexibility_per_activity[act_id] = capable if act.get('requirements') else num_resources

    avg_flexibility = (
        sum(flexibility_per_activity.values()) / num_activities if num_activities > 0 else 0.0
    )

    skill_rarity = {}
    for skill in skills:
        capable_count = sum(1 for res in resources if skill in res.get('skills', {}))
        skill_rarity[skill] = (num_resources - capable_count) / num_resources if num_resources else 0.0

    avg_rarity = sum(skill_rarity.values()) / num_skills if num_skills > 0 else 0.0
    max_rarity = max(skill_rarity.values()) if skill_rarity else 0.0

    total_mastered = sum(len(res.get('skills', {})) for res in resources)
    max_mastered = num_resources * num_skills if num_resources and num_skills else 1
    skill_strength = total_mastered / max_mastered

    resource_availability = num_resources / max(num_activities, 1)
    resource_availability = min(resource_availability, 1.0)

    level_values = [
        level
        for res in resources
        for level in res.get('skills', {}).values()
    ]
    avg_hierarchical_level = sum(level_values) / len(level_values) if level_values else 0.0

    return {
        'num_activities': num_activities,
        'num_resources': num_resources,
        'num_skills': num_skills,
        'num_precedences': num_precedences,
        'graph_density': graph_density,
        'critical_path_length': critical_path_length,
        'avg_skills_per_resource': avg_skills_per_resource,
        'avg_flexibility': avg_flexibility,
        'avg_skill_rarity': avg_rarity,
        'max_skill_rarity': max_rarity,
        'skill_rarity': skill_rarity,
        'skill_strength': skill_strength,
        'resource_availability': resource_availability,
        'avg_hierarchical_level': avg_hierarchical_level,
        'num_levels': num_levels,
    }
