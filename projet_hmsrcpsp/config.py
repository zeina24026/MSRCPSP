def get_config(problem, quick=False):
    """Retourne la configuration GA-LS pour chaque variante hMSRCPSP."""
    if quick:
        return {
            'problem': problem,
            'population_size': 20,
            'schedule_budget': 500,
            'crossover_rate': 0.8,
            'mutation_rate': 0.2,
            'seed': 42,
        }

    return {
        'problem': problem,
        'population_size': 75,
        'schedule_budget': 15000,
        'crossover_rate': 0.8,
        'mutation_rate': 0.2,
        'seed': 42,
    }
