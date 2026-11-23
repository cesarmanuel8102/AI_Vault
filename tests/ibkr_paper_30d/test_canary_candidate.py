from __future__ import annotations

import inspect
import json
import subprocess
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from ibkr_paper_30d.canary_candidate import (
    CanaryCandidateProposal,
    CanaryDiscoveryOutcome,
    CanaryEntryTerms,
    CanaryFlatReturnPlan,
    OwnerPilotAuthorization,
    bind_canary_authorization,
    validate_canary_candidate,
)
from ibkr_paper_30d.autonomous_research import (
    AutonomousTurnMode,
    CanaryCandidateDiscoveryLoop,
    CanaryDiscoveryTurn,
    ResearchRequest,
    ResearchResult,
    ResearchTool,
    build_canary_candidate_bindings,
)
from ibkr_paper_30d.canonical import sha256_json
from ibkr_paper_30d.multi_universe_models import (
    CapitalSleeve,
    CanonicalContractIdentity,
    ContractOwnershipGroup,
    ProductFamilyKey,
)


NOW = datetime(2026, 10, 10, 20, 0, tzinfo=timezone.utc)
ACCOUNT = "a" * 64
SUCCESSOR = "b" * 64
HEAD = "c" * 40
INVOCATION = "d" * 64
RESULT = "e" * 64


def _family() -> ProductFamilyKey:
    return ProductFamilyKey(
        security_type="CRYPTO",
        venue_or_routing="PAXOS",
        quantity_semantics="BASE_UNITS",
        order_representation="LIMIT",
        lifecycle_behavior="CONTINUOUS",
    )


def _contract() -> CanonicalContractIdentity:
    return CanonicalContractIdentity(
        con_id=479624278,
        security_type="CRYPTO",
        currency="USD",
        exchange="PAXOS",
        primary_exchange="",
        local_symbol="BTC.USD",
        trading_class="BTC",
        multiplier="1",
    )


def _proposal(**overrides) -> CanaryCandidateProposal:
    contract = _contract()
    group = ContractOwnershipGroup(
        group_id="canary-candidate-1",
        sleeve=CapitalSleeve.CONTINUOUS_SLEEVE,
        parent_contract=contract,
        member_contracts=(contract,),
        generation=1,
    )
    values = {
        "candidate_id": "candidate-1",
        "invocation_id": "invocation-1",
        "invocation_sha256": INVOCATION,
        "result_sha256": RESULT,
        "account_identity_sha256": ACCOUNT,
        "successor_definition_sha256": SUCCESSOR,
        "approved_head": HEAD,
        "product_family": _family(),
        "canonical_contract": contract,
        "contract_group": group,
        "entry_terms": CanaryEntryTerms(
            action="BUY",
            order_type="LMT",
            limit_price=Decimal("10"),
            time_in_force="DAY",
            outside_regular_hours=True,
        ),
        "quantity": Decimal("0.001"),
        "maximum_debit_usd": Decimal("10"),
        "maximum_loss_usd": Decimal("10"),
        "fee_allowance_usd": Decimal("1"),
        "created_at_utc": NOW,
        "expires_at_utc": NOW + timedelta(minutes=20),
        "flat_return_plan": CanaryFlatReturnPlan(
            action="SELL",
            order_type="LMT",
            quantity=Decimal("0.001"),
            limit_price_rule="MODEL_REFRESHED_MARKETABLE_LIMIT",
            deadline_utc=NOW + timedelta(minutes=15),
            terminal_state="FLAT",
        ),
    }
    values.update(overrides)
    return CanaryCandidateProposal(**values)


def _evidence(proposal: CanaryCandidateProposal, **overrides):
    values = {
        "paper_only": True,
        "fresh": True,
        "broker_write_count": 0,
        "invocation_id": proposal.invocation_id,
        "invocation_sha256": proposal.invocation_sha256,
        "result_sha256": proposal.result_sha256,
        "account_identity_sha256": proposal.account_identity_sha256,
        "successor_definition_sha256": proposal.successor_definition_sha256,
        "approved_head": proposal.approved_head,
        "product_family_sha256": proposal.product_family.sha256,
        "contract_identity_sha256": proposal.canonical_contract.sha256,
        "contract_group_sha256": proposal.contract_group.sha256,
        "entry_terms_sha256": proposal.entry_terms.sha256,
        "quantity": str(proposal.quantity),
        "maximum_debit_usd": str(proposal.maximum_debit_usd),
        "maximum_loss_usd": str(proposal.maximum_loss_usd),
        "fee_allowance_usd": str(proposal.fee_allowance_usd),
        "flat_return_plan_sha256": proposal.flat_return_plan.sha256,
        "contract_qualified": True,
        "market_data_verified": True,
        "broker_feasibility_verified": True,
        "observed_at_utc": NOW,
        "expires_at_utc": NOW + timedelta(minutes=5),
    }
    values.update(overrides)
    return values


def test_exact_read_only_candidate_validation_passes() -> None:
    proposal = _proposal()

    receipt = validate_canary_candidate(
        proposal,
        read_only_capability_evidence=_evidence(proposal),
        now_utc=NOW + timedelta(seconds=1),
    )

    assert receipt.status == "PASS"
    assert receipt.proposal_sha256 == proposal.sha256
    assert receipt.reason_codes == ()


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"invocation_id": "wrong"}, "CANARY_INVOCATION_MISMATCH"),
        ({"invocation_sha256": "0" * 64}, "CANARY_INVOCATION_HASH_MISMATCH"),
        ({"result_sha256": "0" * 64}, "CANARY_RESULT_HASH_MISMATCH"),
        ({"account_identity_sha256": "0" * 64}, "CANARY_ACCOUNT_MISMATCH"),
        ({"successor_definition_sha256": "0" * 64}, "CANARY_SUCCESSOR_MISMATCH"),
        ({"approved_head": "0" * 40}, "CANARY_HEAD_MISMATCH"),
        ({"product_family_sha256": "0" * 64}, "CANARY_FAMILY_MISMATCH"),
        ({"contract_identity_sha256": "0" * 64}, "CANARY_CONTRACT_MISMATCH"),
        ({"contract_group_sha256": "0" * 64}, "CANARY_CONTRACT_GROUP_MISMATCH"),
        ({"entry_terms_sha256": "0" * 64}, "CANARY_ENTRY_TERMS_MISMATCH"),
        ({"quantity": "0.002"}, "CANARY_QUANTITY_MISMATCH"),
        ({"maximum_loss_usd": "11"}, "CANARY_ECONOMICS_MISMATCH"),
        ({"flat_return_plan_sha256": "0" * 64}, "CANARY_FLAT_PLAN_MISMATCH"),
        ({"fresh": False}, "CANARY_CAPABILITY_EVIDENCE_STALE"),
        ({"paper_only": False}, "POSSIBLE_LIVE_CONNECTION"),
        ({"broker_write_count": 1}, "READ_ONLY_DISCOVERY_WRITE_DETECTED"),
    ],
)
def test_every_candidate_binding_fails_closed(change, reason) -> None:
    proposal = _proposal()
    receipt = validate_canary_candidate(
        proposal,
        read_only_capability_evidence=_evidence(proposal, **change),
        now_utc=NOW + timedelta(seconds=1),
    )

    assert receipt.status == "BLOCK"
    assert reason in receipt.reason_codes


def test_expired_candidate_or_capability_evidence_blocks() -> None:
    proposal = _proposal()
    assert "CANARY_CANDIDATE_EXPIRED" in validate_canary_candidate(
        proposal,
        read_only_capability_evidence=_evidence(proposal),
        now_utc=proposal.expires_at_utc,
    ).reason_codes
    assert "CANARY_CAPABILITY_EVIDENCE_STALE" in validate_canary_candidate(
        proposal,
        read_only_capability_evidence=_evidence(
            proposal, expires_at_utc=NOW
        ),
        now_utc=NOW + timedelta(seconds=1),
    ).reason_codes


def test_owner_authorization_is_reduced_to_exact_candidate() -> None:
    proposal = _proposal()
    owner = OwnerPilotAuthorization(
        authorization_id="owner-pilot-1",
        owner_id="owner",
        account_identity_sha256=ACCOUNT,
        successor_definition_sha256=SUCCESSOR,
        approved_head=HEAD,
        maximum_debit_usd=Decimal("20"),
        maximum_loss_usd=Decimal("20"),
        fee_allowance_usd=Decimal("2"),
        maximum_order_count=2,
        issued_at_utc=NOW - timedelta(minutes=1),
        expires_at_utc=NOW + timedelta(hours=1),
    )

    authorization = bind_canary_authorization(
        proposal, owner, NOW + timedelta(seconds=1)
    )

    assert authorization.authorization_id.endswith(proposal.sha256)
    assert authorization.product_family_sha256 == proposal.product_family.sha256
    assert authorization.contract_scope_sha256 == (
        proposal.canonical_contract.sha256,
    )
    assert authorization.maximum_loss_usd == proposal.maximum_loss_usd
    assert authorization.maximum_debit_usd == proposal.maximum_debit_usd
    assert authorization.fee_allowance_usd == proposal.fee_allowance_usd
    assert authorization.maximum_order_count == 2
    assert authorization.expires_at_utc == proposal.expires_at_utc


def test_runtime_release_head_can_supersede_immutable_owner_head() -> None:
    proposal = _proposal().model_copy(update={"approved_head": "d" * 40})
    owner = OwnerPilotAuthorization(
        authorization_id="owner-pilot-1",
        owner_id="owner",
        account_identity_sha256=ACCOUNT,
        successor_definition_sha256=SUCCESSOR,
        approved_head=HEAD,
        maximum_debit_usd=Decimal("20"),
        maximum_loss_usd=Decimal("20"),
        fee_allowance_usd=Decimal("2"),
        maximum_order_count=2,
        issued_at_utc=NOW - timedelta(minutes=1),
        expires_at_utc=NOW + timedelta(hours=1),
    )

    authorization = bind_canary_authorization(
        proposal,
        owner,
        NOW + timedelta(seconds=1),
        effective_approved_head="d" * 40,
    )

    assert authorization.account_identity_sha256 == ACCOUNT


def test_runtime_release_head_mismatch_blocks_authorization() -> None:
    proposal = _proposal().model_copy(update={"approved_head": "d" * 40})
    owner = OwnerPilotAuthorization(
        authorization_id="owner-pilot-1",
        owner_id="owner",
        account_identity_sha256=ACCOUNT,
        successor_definition_sha256=SUCCESSOR,
        approved_head=HEAD,
        maximum_debit_usd=Decimal("20"),
        maximum_loss_usd=Decimal("20"),
        fee_allowance_usd=Decimal("2"),
        maximum_order_count=2,
        issued_at_utc=NOW - timedelta(minutes=1),
        expires_at_utc=NOW + timedelta(hours=1),
    )

    with pytest.raises(ValueError, match="CANARY_HEAD_MISMATCH"):
        bind_canary_authorization(
            proposal,
            owner,
            NOW + timedelta(seconds=1),
            effective_approved_head="e" * 40,
        )


def test_canary_prompt_exposes_host_issued_candidate_bindings() -> None:
    from test_autonomous_research import bundle, request
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider

    value = bundle().model_copy(
        update={"market_data_snapshot": {"gate_status": "BLOCK"}}
    )
    invocation = request(value).model_copy(
        update={
            "model_configuration": {
                "mode": "host-mediated-autonomous-research",
                "canary_authority_context": {
                    "account_identity_sha256": ACCOUNT,
                    "successor_definition_sha256": SUCCESSOR,
                    "approved_head": HEAD,
                },
            }
        }
    )

    payload = CodexAutonomousCLIProvider._canary_prompt_payload(
        invocation, value, [], []
    )
    expected = build_canary_candidate_bindings(invocation)

    assert payload["host_candidate_bindings"] == expected
    assert expected["invocation_id"] == invocation.invocation_id
    assert expected["invocation_sha256"] == sha256_json(invocation)
    assert expected["account_identity_sha256"] == ACCOUNT
    assert expected["successor_definition_sha256"] == SUCCESSOR
    assert expected["approved_head"] == HEAD
    assert len(expected["result_sha256"]) == 64
    assert "host_candidate_bindings" in payload["output_contract"]["candidate_binding"]
    assert payload["lifecycle_semantics"]["entry_what_if_required"] is True
    assert payload["lifecycle_semantics"]["fee_allowance_scope"] == "TOTAL_ENTRY_AND_FLAT_RETURN_COSTS"
    assert "ONE order" in payload["lifecycle_semantics"]["commission_interpretation"]
    assert "not an authoritative exit fee" in payload["lifecycle_semantics"]["commission_interpretation"]
    assert (
        payload["lifecycle_semantics"]["pre_entry_exit_what_if_required"]
        is False
    )
    assert "position does not yet exist" in payload["lifecycle_semantics"][
        "pre_entry_exit_what_if_interpretation"
    ]


def test_no_candidate_is_valid_and_host_has_no_fallback_universe() -> None:
    outcome = CanaryDiscoveryOutcome(
        decision="NO_CANDIDATE",
        invocation_sha256=INVOCATION,
        result_sha256=RESULT,
        transcript_sha256=sha256_json([]),
    )
    assert outcome.proposal is None
    source = inspect.getsource(__import__("ibkr_paper_30d.canary_candidate", fromlist=["*"]))
    assert "FALLBACK_CANDIDATE" not in source
    assert "ALLOWED_SYMBOLS" not in source
    assert "ALLOWED_SECURITY_TYPES" not in source


def test_no_candidate_preserves_the_agents_explanation_and_result_hash():
    from test_autonomous_research import bundle, request
    from types import SimpleNamespace
    value = bundle()
    turn = CanaryDiscoveryTurn(mode=AutonomousTurnMode.FINAL, decision="NO_CANDIDATE",
        reasoning_summary="Fresh liquidity cannot support a bounded technical round trip.")
    events = []
    provider = SimpleNamespace(next_canary_candidate=lambda *args, **kwargs: turn)
    toolbox = SimpleNamespace(manifest=lambda: [])
    outcome = CanaryCandidateDiscoveryLoop(provider, toolbox,
        event_persister=lambda kind, payload: events.append((kind,payload))).run(request(value),value)
    assert outcome.decision == "NO_CANDIDATE" and outcome.proposal is None
    assert events[-1][1]["reasoning_summary"] == turn.reasoning_summary
    assert events[-1][1]["result_sha256"] == sha256_json(turn)

def test_model_authored_flat_return_plan_must_exactly_flat_candidate() -> None:
    with pytest.raises(ValueError, match="flat-return quantity"):
        _proposal(
            flat_return_plan=CanaryFlatReturnPlan(
                action="SELL",
                order_type="LMT",
                quantity=Decimal("0.002"),
                limit_price_rule="MODEL_REFRESHED_MARKETABLE_LIMIT",
                deadline_utc=NOW + timedelta(minutes=15),
                terminal_state="FLAT",
            )
        )


def test_dedicated_discovery_persists_research_and_accepted_candidate_hash() -> None:
    from test_autonomous_research import bundle, request

    candidate = _proposal()
    turns = [
        CanaryDiscoveryTurn(
            mode=AutonomousTurnMode.RESEARCH,
            research_requests=[
                ResearchRequest(
                    request_id="research-1",
                    tool=ResearchTool.RESOLVE_CONTRACT,
                    arguments={"symbol": "MODEL_SELECTED"},
                    purpose="Qualify the model-selected candidate",
                )
            ],
            reasoning_summary="Qualify the selected contract.",
        ),
        CanaryDiscoveryTurn(
            mode=AutonomousTurnMode.FINAL,
            decision="CANDIDATE",
            proposal=candidate,
            reasoning_summary="Exact candidate selected by Codex.",
        ),
    ]

    class Provider:
        def next_canary_candidate(self, *args, **kwargs):
            return turns.pop(0)

    class Toolbox:
        def manifest(self):
            return [{"name": "RESOLVE_CONTRACT", "read_only": True}]

        def execute(self, research_request, input_bundle):
            return ResearchResult(
                request_id=research_request.request_id,
                tool=research_request.tool,
                success=True,
                data={"qualified": True},
            )

    events = []
    value = bundle().model_copy(
        update={"market_data_snapshot": {"gate_status": "BLOCK"}}
    )
    outcome = CanaryCandidateDiscoveryLoop(
        Provider(), Toolbox(), event_persister=lambda kind, payload: events.append((kind, payload))
    ).run(request(value), value)

    assert outcome.decision == "CANDIDATE"
    assert outcome.proposal == candidate
    assert [kind for kind, _ in events] == [
        "CANARY_DISCOVERY_RESEARCH_EVENT",
        "CANARY_CANDIDATE_ACCEPTED",
    ]
    assert events[-1][1]["candidate_sha256"] == candidate.sha256


def test_canary_discovery_does_not_start_another_model_turn_after_deadline(
    monkeypatch,
) -> None:
    from test_autonomous_research import bundle, request

    clock = [200.0]
    monkeypatch.setattr(
        "ibkr_paper_30d.autonomous_research.time.monotonic",
        lambda: clock[0],
    )
    research = CanaryDiscoveryTurn(
        mode=AutonomousTurnMode.RESEARCH,
        research_requests=[
            ResearchRequest(
                request_id="canary-deadline-research",
                tool=ResearchTool.RESOLVE_CONTRACT,
                arguments={"symbol": "BTC", "security_type": "CRYPTO"},
                purpose="Use the bounded canary discovery budget.",
            )
        ],
        reasoning_summary="Qualify the candidate before deciding.",
    )

    class Provider:
        calls = 0

        def next_canary_candidate(self, *args, **kwargs):
            self.calls += 1
            if self.calls > 1:
                raise AssertionError("a second canary model turn crossed the deadline")
            return research

    class Toolbox:
        def manifest(self):
            return [{"name": "RESOLVE_CONTRACT", "read_only": True}]

        def execute(self, research_request, input_bundle):
            clock[0] = 261.0
            return ResearchResult(
                request_id=research_request.request_id,
                tool=research_request.tool,
                success=True,
                data={"qualified": True},
            )

    value = bundle()
    invocation = request(value).model_copy(update={"timeout_seconds": 60})
    provider = Provider()

    with pytest.raises(TimeoutError, match="canary discovery invocation timed out"):
        CanaryCandidateDiscoveryLoop(provider, Toolbox()).run(invocation, value)

    assert provider.calls == 1


def test_real_codex_provider_has_attested_read_only_canary_mode() -> None:
    from test_autonomous_research import bundle, request
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider

    captured = {}
    value = bundle().model_copy(
        update={"market_data_snapshot": {"gate_status": "BLOCK"}}
    )
    invocation = request(value).model_copy(
        update={
            "model_configuration": {
                "mode": "host-mediated-autonomous-research",
                "canary_authority_context": {
                    "account_identity_sha256": ACCOUNT,
                    "successor_definition_sha256": SUCCESSOR,
                    "approved_head": HEAD,
                },
            }
        }
    )

    def runner(command, **kwargs):
        captured["command"] = command
        captured["payload"] = json.loads(kwargs["input"])
        output_path = command[command.index("--output-last-message") + 1]
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_CANDIDATE",
                    "proposal": None,
                    "reasoning_summary": "No exact candidate is justified.",
                },
                handle,
            )
        stdout = "\n".join(
            [
                json.dumps(
                    {
                        "type": "thread.started",
                        "thread_id": "t",
                        "actual_model": invocation.requested_model,
                    }
                ),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    turn = CodexAutonomousCLIProvider(runner=runner).next_canary_candidate(
        invocation, value, [], [{"tool": "RESOLVE_CONTRACT"}]
    )

    assert turn.decision == "NO_CANDIDATE"
    assert captured["command"][captured["command"].index("--sandbox") + 1] == "read-only"
    assert captured["payload"]["mandate"]["predefined_symbol_universe"] is False
    assert captured["payload"]["mandate"]["broker_writes_prohibited"] is True


def test_canary_provider_repairs_one_semantically_invalid_final_without_research_restart() -> None:
    from test_autonomous_research import bundle, request
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider

    value = bundle().model_copy(
        update={"market_data_snapshot": {"gate_status": "BLOCK"}}
    )
    invocation = request(value).model_copy(
        update={
            "model_configuration": {
                "canary_authority_context": {
                    "account_identity_sha256": ACCOUNT,
                    "successor_definition_sha256": SUCCESSOR,
                    "approved_head": HEAD,
                }
            }
        }
    )
    payloads = []

    def runner(command, **kwargs):
        payloads.append(json.loads(kwargs["input"]))
        output_path = command[command.index("--output-last-message") + 1]
        output = {
            "mode": "FINAL",
            "research_requests": [],
            "decision": "CANDIDATE" if len(payloads) == 1 else "NO_CANDIDATE",
            "proposal": None,
            "reasoning_summary": "Preserve the decision; repair only the contract.",
        }
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(output, handle)
        stdout = "\n".join(
            [
                json.dumps(
                    {
                        "type": "thread.started",
                        "thread_id": "t",
                        "actual_model": invocation.requested_model,
                    }
                ),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(runner=runner)
    turn = provider.next_canary_candidate(invocation, value, [], [])

    assert turn.decision == "NO_CANDIDATE"
    assert len(payloads) == 2
    assert "semantic_repair" not in payloads[0]
    repair = payloads[1]["semantic_repair"]
    assert repair["attempt"] == 1
    assert repair["maximum_attempts"] == 1
    assert repair["invalid_output"]["decision"] == "CANDIDATE"
    assert "canary decision/proposal mismatch" in repair["validation_errors"][0]["message"]
    assert provider.last_failure_code is None
    assert provider.last_failure_detail is None


def test_canary_provider_retries_transient_exit_one_before_accepting_turn() -> None:
    from test_autonomous_research import bundle, request
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider

    value = bundle().model_copy(
        update={"market_data_snapshot": {"gate_status": "BLOCK"}}
    )
    invocation = request(value).model_copy(
        update={
            "model_configuration": {
                "canary_authority_context": {
                    "account_identity_sha256": ACCOUNT,
                    "successor_definition_sha256": SUCCESSOR,
                    "approved_head": HEAD,
                }
            }
        }
    )
    attempts = []
    delays = []

    def runner(command, **kwargs):
        attempts.append(command)
        if len(attempts) == 1:
            return subprocess.CompletedProcess(
                command, 1, stdout="", stderr="transient failure"
            )
        output_path = command[command.index("--output-last-message") + 1]
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_CANDIDATE",
                    "proposal": None,
                    "reasoning_summary": "No exact candidate is justified.",
                },
                handle,
            )
        stdout = "\n".join(
            [
                json.dumps(
                    {
                        "type": "thread.started",
                        "thread_id": "t",
                        "actual_model": invocation.requested_model,
                    }
                ),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        retry_sleep=delays.append,
    )

    turn = provider.next_canary_candidate(invocation, value, [], [])

    assert turn.decision == "NO_CANDIDATE"
    assert len(attempts) == 2
    assert delays == [1.0]
    assert provider.last_failure_code is None


def test_canary_owner_exception_retries_incomplete_success() -> None:
    from test_autonomous_research import bundle, request
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider

    value = bundle().model_copy(
        update={"market_data_snapshot": {"gate_status": "BLOCK"}}
    )
    invocation = request(value).model_copy(
        update={
            "model_configuration": {
                "canary_authority_context": {
                    "account_identity_sha256": ACCOUNT,
                    "successor_definition_sha256": SUCCESSOR,
                    "approved_head": HEAD,
                }
            }
        }
    )
    attempts = []
    delays = []

    def runner(command, **kwargs):
        attempts.append(command)
        output_path = command[command.index("--output-last-message") + 1]
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "NO_CANDIDATE",
                    "proposal": None,
                    "reasoning_summary": "No exact candidate is justified.",
                },
                handle,
            )
        events = [{"type": "thread.started", "thread_id": "t"}]
        if len(attempts) > 1:
            events.append({"type": "turn.completed"})
        return subprocess.CompletedProcess(
            command,
            0,
            stdout="\n".join(json.dumps(event) for event in events),
            stderr="",
        )

    provider = CodexAutonomousCLIProvider(
        runner=runner,
        retry_sleep=delays.append,
        owner_model_attestation_exception_sha256="e" * 64,
    )

    turn = provider.next_canary_candidate(invocation, value, [], [])

    assert turn.decision == "NO_CANDIDATE"
    assert len(attempts) == 2
    assert delays == [1.0]
    assert provider.last_failure_code is None


def test_canary_provider_exhaustion_preserves_precise_validation_detail() -> None:
    from test_autonomous_research import bundle, request
    from ibkr_paper_30d.autonomous_research import CodexAutonomousCLIProvider

    value = bundle().model_copy(
        update={"market_data_snapshot": {"gate_status": "BLOCK"}}
    )
    invocation = request(value).model_copy(
        update={
            "model_configuration": {
                "canary_authority_context": {
                    "account_identity_sha256": ACCOUNT,
                    "successor_definition_sha256": SUCCESSOR,
                    "approved_head": HEAD,
                }
            }
        }
    )

    def runner(command, **kwargs):
        output_path = command[command.index("--output-last-message") + 1]
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "mode": "FINAL",
                    "research_requests": [],
                    "decision": "CANDIDATE",
                    "proposal": None,
                    "reasoning_summary": "Still structurally inconsistent.",
                },
                handle,
            )
        stdout = "\n".join(
            [
                json.dumps(
                    {
                        "type": "thread.started",
                        "thread_id": "t",
                        "actual_model": invocation.requested_model,
                    }
                ),
                json.dumps({"type": "turn.completed"}),
            ]
        )
        return subprocess.CompletedProcess(command, 0, stdout=stdout, stderr="")

    provider = CodexAutonomousCLIProvider(runner=runner)
    with pytest.raises(RuntimeError, match="CANARY_DISCOVERY_CODEX_OUTPUT_INVALID"):
        provider.next_canary_candidate(invocation, value, [], [])

    assert provider.last_failure_code == "OUTPUT_INVALID"
    assert "canary decision/proposal mismatch" in provider.last_failure_detail
