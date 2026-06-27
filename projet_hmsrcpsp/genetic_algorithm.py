"""Cadre génétique hybride GA-LS (Snauwaert & Vanhoucke, 2025)."""

import random
from copy import deepcopy

from local_search import apply_local_searches
from scheduler import (
    activity_total_demand,
    evaluate_chromosome,
    random_precedence_feasible_al,
    repair_activity_list,
)


class GeneticAlgorithm:
    """Algorithme génétique avec PSGS et recherches locales."""

    def __init__(self, instance, config):
        self.instance = instance
        self.config = config
        self.rng = random.Random(config.get('seed'))
        self.activity_ids = list(instance['activities'].keys())
        self.population = []
        self.elite = []
        self.schedules_generated = 0

    def run(self):
        budget = self.config['schedule_budget']
        population_size = self.config['population_size']

        print(f"[GA] Initialisation population ({population_size})...")
        self.population = self.initialize_population()
        self.population = self.evaluate_population(self.population)
        self.population.sort(key=lambda sol: sol['fitness'])
        self.elite = deepcopy(self.population[:2])
        print(f"[GA] Meilleure solution initiale : {self.population[0]['fitness']:.2f}")

        generation = 0
        while self.schedules_generated < budget:
            generation += 1
            new_population = []

            for index in range(0, population_size, 2):
                parent_a = self.population[index]
                parent_b = self.tournament_select()
                child_a, child_b = self.create_children(parent_a, parent_b)
                best_child = child_a if child_a['fitness'] <= child_b['fitness'] else child_b
                new_population.append(best_child)
                if len(new_population) < population_size:
                    second_child = child_b if best_child is child_a else child_a
                    new_population.append(second_child)

            self.population = new_population[:population_size]
            self.population = apply_local_searches(self.population, self.instance, self.config, self)
            for solution in self.population:
                if solution.get('schedule') is None:
                    self.evaluate_solution(solution)
            self.population.sort(key=lambda sol: sol['fitness'])
            self.update_elite()

            if generation % 25 == 0:
                print(
                    f"[GA] Gen {generation} | schedules={self.schedules_generated} "
                    f"| best={self.population[0]['fitness']:.2f}"
                )

        best = min(self.elite + self.population, key=lambda sol: sol['fitness'])
        return best

    def initialize_population(self):
        return [self.generate_random_chromosome() for _ in range(self.config['population_size'])]

    def generate_random_chromosome(self):
        activity_list = random_precedence_feasible_al(self.instance, self.rng)
        priority_rule_list = [self.rng.randint(1, 3) for _ in activity_list]
        return {
            'activity_list': activity_list,
            'priority_rule_list': priority_rule_list,
            'schedule': None,
            'fitness': float('inf'),
        }

    def evaluate_solution(self, solution):
        evaluate_chromosome(self.instance, solution, self.config['problem'])
        self.schedules_generated += 1
        return solution

    def evaluate_population(self, population):
        for solution in population:
            self.evaluate_solution(solution)
        population.sort(key=lambda sol: sol['fitness'])
        population = apply_local_searches(population, self.instance, self.config, self)
        for solution in population:
            if solution.get('schedule') is None:
                self.evaluate_solution(solution)
        population.sort(key=lambda sol: sol['fitness'])
        return population

    def tournament_select(self):
        candidates = self.rng.sample(self.population, k=min(2, len(self.population)))
        return min(candidates, key=lambda sol: sol['fitness'])

    def create_children(self, parent_a, parent_b):
        if self.rng.random() < self.config['crossover_rate']:
            child_a = {
                'activity_list': self.low_demand_crossover(parent_a['activity_list'], parent_b['activity_list']),
                'priority_rule_list': self.two_point_crossover(
                    parent_a['priority_rule_list'], parent_b['priority_rule_list']
                ),
            }
            child_b = {
                'activity_list': self.low_demand_crossover(parent_b['activity_list'], parent_a['activity_list']),
                'priority_rule_list': self.two_point_crossover(
                    parent_b['priority_rule_list'], parent_a['priority_rule_list']
                ),
            }
        else:
            child_a = {
                'activity_list': parent_a['activity_list'][:],
                'priority_rule_list': parent_a['priority_rule_list'][:],
            }
            child_b = {
                'activity_list': parent_b['activity_list'][:],
                'priority_rule_list': parent_b['priority_rule_list'][:],
            }

        self.mutate(child_a)
        self.mutate(child_b)
        child_a['schedule'] = None
        child_a['fitness'] = float('inf')
        child_b['schedule'] = None
        child_b['fitness'] = float('inf')

        self.evaluate_solution(child_a)
        self.evaluate_solution(child_b)
        return child_a, child_b

    def low_demand_crossover(self, parent_a, parent_b):
        demands = {
            act_id: activity_total_demand(self.instance['activities'][act_id])
            for act_id in self.activity_ids
        }
        avg_demand = sum(demands.values()) / len(demands) if demands else 0
        ranges = self._low_demand_ranges(parent_a, demands, avg_demand)
        if len(ranges) < 2:
            return repair_activity_list(parent_a[:], self.instance)

        ranges.sort(key=lambda item: item[1] - item[0], reverse=True)
        first_start, first_end = ranges[0]
        second_start, second_end = ranges[1]
        point_a = (first_start + first_end) // 2
        point_b = (second_start + second_end) // 2
        left, right = sorted((point_a, point_b))

        child = parent_a[:left] + [act for act in parent_b if act in parent_a[left:right]] + parent_a[right:]
        missing = [act for act in self.activity_ids if act not in child]
        child.extend(missing)
        return repair_activity_list(child, self.instance)

    def _low_demand_ranges(self, activity_list, demands, avg_demand):
        ranges = []
        start = None
        for index, act_id in enumerate(activity_list):
            if demands.get(act_id, 0) < avg_demand:
                if start is None:
                    start = index
            elif start is not None:
                ranges.append((start, index - 1))
                start = None
        if start is not None:
            ranges.append((start, len(activity_list) - 1))
        return ranges

    def two_point_crossover(self, parent_a, parent_b):
        size = len(parent_a)
        if size < 2:
            return parent_a[:]
        point_a, point_b = sorted(self.rng.sample(range(size), 2))
        child = parent_a[:]
        child[point_a:point_b + 1] = parent_b[point_a:point_b + 1]
        return child

    def mutate(self, solution):
        if self.rng.random() < self.config['mutation_rate'] and len(solution['activity_list']) >= 2:
            i, j = self.rng.sample(range(len(solution['activity_list'])), 2)
            solution['activity_list'][i], solution['activity_list'][j] = (
                solution['activity_list'][j], solution['activity_list'][i]
            )
            solution['activity_list'] = repair_activity_list(solution['activity_list'], self.instance)

        if self.rng.random() < self.config['mutation_rate']:
            if self.rng.random() < 0.5 and len(solution['priority_rule_list']) >= 2:
                i, j = self.rng.sample(range(len(solution['priority_rule_list'])), 2)
                solution['priority_rule_list'][i], solution['priority_rule_list'][j] = (
                    solution['priority_rule_list'][j], solution['priority_rule_list'][i]
                )
            else:
                index = self.rng.randrange(len(solution['priority_rule_list']))
                current = solution['priority_rule_list'][index]
                options = [rule for rule in (1, 2, 3) if rule != current]
                solution['priority_rule_list'][index] = self.rng.choice(options)

    def update_elite(self):
        candidates = self.elite + self.population[:2]
        candidates.sort(key=lambda sol: sol['fitness'])
        self.elite = deepcopy(candidates[:2])
