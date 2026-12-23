
from __future__ import annotations

import json
from copy import deepcopy
from typing import Any


STANDARD = "MACACHOR-M2M"
VERSION = "1.0"

CLASSIFICATIONS = {
    "observed",
    "derived",
    "inferred",
    "assumed"
}

CORRESPONDENCE_STATES = {
    "untested",
    "passed",
    "failed",
    "not_applicable"
}


def validate_message(message: dict) -> dict:
    """Validate the Macachor M2M semantic contract."""

    errors = []
    warnings = []

    def require(path, obj, keys):
        for key in keys:
            if key not in obj:
                errors.append(f"{path}.{key}: missing")

    if not isinstance(message, dict):
        return {
            "valid": False,
            "errors": ["Message must be a JSON object."]
        }

    require(
        "root",
        message,
        [
            "standard", "version", "message_id",
            "message_type", "compass", "territory",
            "observation", "structure", "provenance",
            "uncertainty", "correspondence",
            "receiving_system"
        ]
    )

    if errors:
        return {"valid": False, "errors": errors}

    if message["standard"] != STANDARD:
        errors.append("Unrecognized M2M standard.")

    if message["version"] != VERSION:
        errors.append("Unsupported specification version.")

    compass = message["compass"]
    territory = message["territory"]
    observation = message["observation"]
    structure = message["structure"]
    provenance = message["provenance"]
    uncertainty = message["uncertainty"]
    correspondence = message["correspondence"]

    require(
        "compass", compass,
        ["reference", "principle", "correspondence_is_test"]
    )

    require(
        "territory", territory,
        ["identity", "description", "dimensionality",
         "representation_scope", "physical_boundaries_claimed"]
    )

    require(
        "observation", observation,
        ["property", "value", "unit", "classification",
         "method", "conditions", "timestamp"]
    )

    require(
        "structure", structure,
        ["properties", "relationships", "invariants", "constraints"]
    )

    require(
        "provenance", provenance,
        ["source", "instrument", "calibration",
         "original_data_reference", "transformation_history"]
    )

    require(
        "uncertainty", uncertainty,
        ["value", "unit", "method", "limitations"]
    )

    require(
        "correspondence", correspondence,
        ["status", "test_method", "evidence",
         "contradictions", "reviewer"]
    )

    if errors:
        return {"valid": False, "errors": errors}

    if compass["reference"] != "THE_MACACHOR":
        errors.append("Invalid compass reference.")

    if compass["correspondence_is_test"] is not True:
        errors.append("Correspondence must remain the test.")

    if not territory["identity"]:
        errors.append("Physical identity is required.")

    if not territory["description"]:
        errors.append("Territory description is required.")

    if not territory["representation_scope"]:
        errors.append("Representation scope must be declared.")

    if territory["physical_boundaries_claimed"] is True:
        warnings.append(
            "Representation boundaries must not be asserted "
            "as limits of sovereign territory."
        )

    classification = observation["classification"]

    if classification not in CLASSIFICATIONS:
        errors.append("Invalid observation classification.")

    if classification == "observed":
        if not provenance["source"]:
            errors.append("Observed data requires a source.")

        if not observation["method"]:
            errors.append("Observed data requires a method.")

    if classification in {"derived", "inferred", "assumed"}:
        if not provenance["transformation_history"]:
            errors.append(
                "Derived, inferred or assumed information "
                "requires derivation lineage."
            )

    if correspondence["status"] not in CORRESPONDENCE_STATES:
        errors.append("Invalid correspondence status.")

    if correspondence["status"] == "passed":
        if not correspondence["test_method"]:
            errors.append("Passed correspondence requires a test method.")

        if not correspondence["evidence"]:
            errors.append("Passed correspondence requires evidence.")

    if correspondence["status"] == "failed":
        warnings.append(
            "Correspondence failure must remain visible "
            "and must not be represented as validated."
        )

    if uncertainty["value"] is None:
        warnings.append(
            "Uncertainty has not been quantified or specified."
        )

    if not isinstance(structure["relationships"], list):
        errors.append("Relationships must be a list.")

    if not isinstance(provenance["transformation_history"], list):
        errors.append("Transformation history must be a list.")

    return {
        "standard": STANDARD,
        "version": VERSION,
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "correspondence_status": correspondence["status"],
        "physical_truth_proven": False
    }


def prepare_for_transmission(message: dict) -> str:
    """Validate and serialize without changing semantic content."""

    result = validate_message(message)

    if not result["valid"]:
        raise ValueError(json.dumps(result, indent=2))

    return json.dumps(
        message,
        ensure_ascii=False,
        sort_keys=True,
        indent=2
    )


def receive_message(raw_message: str) -> dict:
    """Receive an M2M message and preserve the original payload."""

    message = json.loads(raw_message)
    audit = validate_message(message)

    return {
        "original_message": deepcopy(message),
        "audit": audit,
        "accepted_for_processing": audit["valid"]
    }


def compare_semantics(sender: dict, receiver: dict) -> dict:
    """Detect changes to the foundational semantic contract."""

    fields = [
        ("standard",),
        ("version",),
        ("compass", "reference"),
        ("compass", "principle"),
        ("territory", "identity"),
        ("territory", "dimensionality"),
        ("observation", "classification"),
        ("observation", "property"),
        ("observation", "unit")
    ]

    differences = []

    for path in fields:
        a, b = sender, receiver

        for key in path:
            a = a.get(key) if isinstance(a, dict) else None
            b = b.get(key) if isinstance(b, dict) else None

        if a != b:
            differences.append({
                "field": ".".join(path),
                "sender": a,
                "receiver": b
            })

    return {
        "semantic_integrity": len(differences) == 0,
        "differences": differences
    }


if __name__ == "__main__":
    print("MACACHOR M2M FOUNDATION", VERSION)
    print("Validator ready.")
