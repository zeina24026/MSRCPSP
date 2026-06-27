import os
from msrcp_parser import parse_msrcp, compute_instance_features


def load_instance(path):
    """Charge une instance MSRCPSP (.msrcp)."""

    _, extension = os.path.splitext(path)

    if extension.lower() != ".msrcp":
        raise ValueError(
            f"Format non supporté : {extension}. "
            "Seules les instances .msrcp sont acceptées."
        )

    return parse_msrcp(path)


def get_instance_features(instance):
    """Retourne les caractéristiques de l'instance."""
    return compute_instance_features(instance)