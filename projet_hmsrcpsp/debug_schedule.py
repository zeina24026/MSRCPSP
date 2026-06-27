from msrcp_parser import parse_msrcp
from genetic_algorithm import GeneticAlgorithm
from config import get_config
import random

# Load instance
instance = parse_msrcp('instances/MSLIB4/MSLIB_Set4_1.msrcp')

print("Instance loaded:")
print(f"Activities: {len(instance['activities'])}")
print(f"Resources: {len(instance['resources'])}")
print(f"Skills: {instance['skills']}")

print("\n=== Test Schedule Decoding ===")

config = get_config('TLR')

ga = GeneticAlgorithm(instance, config)

# chromosome simple
chromosome = {
    'activity_list': list(instance['activities'].keys()),

    # règles de priorité PSGS
    'priority_rule_list': [
        random.randint(1, 3)
        for _ in instance['activities']
    ]
}

# Evaluation
result = ga.evaluate_solution(chromosome)

print("\n=== Evaluation Result ===")
print(result)