from openpyxl import Workbook
import os


def export_results_to_excel(
    excel_path,
    instance_name,
    instance_features,
    solution_summary,
    execution_time=None,
    iterations=None,
    convergence=None,
):
    """
    Ajoute les résultats d'une instance dans un fichier Excel.
    Si le fichier n'existe pas, il est créé.
    """

    if os.path.exists(excel_path):
        from openpyxl import load_workbook
        wb = load_workbook(excel_path)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active

        ws.append([
            "Instance",
            "Fitness",
            "Makespan",
            "Execution Time (s)",
            "Iterations",
            "Convergence",

            "Scheduled Activities",
            "Total Activities",
            "Complete Schedule",

            "Total Cost",
            "Total Usage Cost",
            "Total Rework",

            # Caractéristiques
            *instance_features.keys()
        ])

    row = [
        instance_name,

        solution_summary.get("fitness"),
        solution_summary.get("makespan"),

        execution_time,
        iterations,
        convergence,

        solution_summary.get("scheduled_activities"),
        solution_summary.get("total_activities"),
        solution_summary.get("complete_schedule"),

        solution_summary.get("total_cost"),
        solution_summary.get("total_usage_cost"),
        solution_summary.get("total_rework"),

        *instance_features.values()
    ]

    ws.append(row)
    wb.save(excel_path)