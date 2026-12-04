import json

import pytest

from connectivity.policy import load_policy
from scripts.generate_connectivity_policy import render, validate


def test_policy_is_loaded_from_shared_contract():
    policy = load_policy()
    assert policy["schema_version"] == "connectivity.v1"
    assert policy["classes"]["A"]["order"][-1] == "sat_sim"
    assert policy["identity"]["server_idempotency"] == ["device_id", "message_id"]


def test_invalid_policy_rejects_unknown_provider_and_duplicate_order():
    policy = load_policy()
    policy["classes"]["A"]["order"].append("bogus")
    with pytest.raises(ValueError):
        validate(policy)
    policy = load_policy()
    policy["classes"]["A"]["order"].append("http")
    with pytest.raises(ValueError):
        validate(policy)


def test_header_render_is_deterministic():
    policy = load_policy()
    assert render(policy) == render(json.loads(json.dumps(policy)))
