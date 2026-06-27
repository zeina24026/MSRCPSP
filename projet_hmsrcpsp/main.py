import argparse
import glob
import os
import time
import re

from config import get_config
from genetic_algorithm import GeneticAlgorithm
from problem_instances import (
    get_instance_features,
    load_instance
)

from utils import (
    summarize_solution,
    save_results_excel
)


# ======================
# Arguments
# ======================

def parse_args():

    parser = argparse.ArgumentParser(
        description="Résolution hMSRCPSP avec GA"
    )

    parser.add_argument(
        "--problem",
        required=True,
        choices=[
            "TLR",
            "RLF",
            "CRS",
            "HRU",
            "QRP",
            "VAD"
        ]
    )

    parser.add_argument(
        "--instance",
        type=str
    )

    parser.add_argument(
        "--batch",
        type=str
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None
    )

    parser.add_argument(
        "--output",
        default="results/results.xlsx"
    )

    parser.add_argument(
        "--quick",
        action="store_true"
    )

    return parser.parse_args()


# ======================
# Affichage caractéristiques
# ======================

def print_instance_features(features):

    print("\n=== Caractéristiques ===")

    for k, v in features.items():

        print(f"{k}: {v}")


# ======================
# Une instance
# ======================

def run_single(
    problem,
    instance_path,
    output_path,
    quick
):

    start = time.time()

    print("\nChargement :", instance_path)

    instance = load_instance(
        instance_path
    )

    features = get_instance_features(
        instance
    )

    print_instance_features(
        features
    )

    config = get_config(
        problem,
        quick=quick
    )

    print(
        f"\nLancement GA"
        f"\nVariante={problem}"
        f"\nPopulation={config['population_size']}"
        f"\nBudget={config['schedule_budget']}"
    )

    ga = GeneticAlgorithm(
        instance,
        config
    )

    best = ga.run()

    runtime = round(
        time.time() - start,
        2
    )

    summary = summarize_solution(
        best,
        instance,
        problem
    )

    print("\n=== Résultat ===")

    print(
        "Fitness :",
        summary["fitness"]
    )

    print(
        "Makespan :",
        summary["makespan"]
    )

    print(
        "Temps :",
        runtime
    )

    print(
        "Itérations :",
        ga.schedules_generated
    )

    os.makedirs(
        os.path.dirname(
            output_path
        ),
        exist_ok=True
    )

    save_results_excel(

        excel_path=output_path,

        instance_name=os.path.basename(
            instance_path
        ),

        summary=summary,

        execution_time=runtime,

        iterations=ga.schedules_generated,

        convergence="Convergée"

    )

    print(
        "\nSauvegardé :",
        output_path
    )


# ======================
# Batch
# ======================

def run_batch(
    problem,
    batch_dir,
    output_path,
    quick,
    limit
):

    instances = sorted(

        glob.glob(
            os.path.join(
                batch_dir,
                "*.msrcp"
            )
        ),

        key=lambda x:

        int(
            re.search(
                r"Set4_(\d+)",
                os.path.basename(x)
            ).group(1)
        )
    )

    if not instances:

        raise Exception(
            "Aucune instance"
        )

    if limit:

        instances = instances[:limit]

    print("\nOrdre :")

    for f in instances:

        print(
            os.path.basename(f)
        )

    print(
        "\nInstances :",
        len(instances)
    )

    for i, file in enumerate(
        instances,
        start=1
    ):

        print(
            f"\n===== {i}/{len(instances)} ====="
        )

        run_single(
            problem,
            file,
            output_path,
            quick
        )


# ======================
# MAIN
# ======================

def main():

    args = parse_args()

    if not args.instance and not args.batch:

        raise Exception(
            "Utiliser --instance ou --batch"
        )

    if args.batch:

        run_batch(

            args.problem,

            args.batch,

            args.output,

            args.quick,

            args.limit

        )

    else:

        run_single(

            args.problem,

            args.instance,

            args.output,

            args.quick

        )


if __name__ == "__main__":

    main()