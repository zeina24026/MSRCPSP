import os

from openpyxl import (
    Workbook,
    load_workbook
)

from scheduler import (
    compute_makespan,
    compute_total_cost,
    compute_total_rework,
    compute_total_usage,
)


# ==========================
# Résumé solution
# ==========================

def summarize_solution(
    solution,
    instance,
    problem
):

    schedule = solution.get(
        "schedule",
        []
    )

    summary = {

        "fitness":
        solution.get(
            "fitness"
        ),

        "makespan":

        compute_makespan(
            schedule
        )

        if schedule

        else None,

        "scheduled_activities":

        len(
            schedule
        ),

        "total_activities":

        len(
            instance[
                "activities"
            ]
        ),

        "complete_schedule":

        len(
            schedule
        )

        ==

        len(
            instance[
                "activities"
            ]
        )

    }

    if schedule:

        if problem == "CRS":

            summary[
                "total_cost"
            ] = compute_total_cost(
                schedule,
                instance
            )

        elif problem == "HRU":

            summary[
                "total_usage_cost"
            ] = compute_total_usage(
                schedule,
                instance
            )

        elif problem == "QRP":

            summary[
                "total_rework"
            ] = compute_total_rework(
                schedule,
                instance
            )

    return summary


# ==========================
# Sauvegarde Excel
# ==========================

def save_results_excel(

        excel_path,

        instance_name,

        summary,

        execution_time,

        iterations,

        convergence

):

    # ======================
    # Calcul difficulté
    # ======================

    makespan = summary["makespan"]

    temps = execution_time

    iterations_norm = iterations / 1000


    difficulty_score = (

        0.4 * temps

        +

        0.4 * iterations_norm

        +

        0.2 * makespan

    )


    if difficulty_score < 40:

        difficulty_class = "Facile"

    elif difficulty_score < 80:

        difficulty_class = "Moyenne"

    else:

        difficulty_class = "Difficile"


    # ======================
    # Charger Excel
    # ======================

    if os.path.exists(
        excel_path
    ):

        workbook = load_workbook(
            excel_path
        )

        sheet = workbook.active

    else:

        workbook = Workbook()

        sheet = workbook.active

        sheet.title = "GA Results"

        sheet.append([

            "Instance",

            "Makespan",

            "Execution Time (s)",

            "Iterations",

            "Convergence",

            "Difficulty Score",

            "Difficulty Class"

        ])


    # ======================
    # Ajouter ligne
    # ======================

    sheet.append([

        instance_name,

        makespan,

        round(
            execution_time,
            2
        ),

        iterations,

        convergence,

        round(
            difficulty_score,
            2
        ),

        difficulty_class

    ])


    # ======================
    # Sauvegarde
    # ======================

    workbook.save(
        excel_path
    )