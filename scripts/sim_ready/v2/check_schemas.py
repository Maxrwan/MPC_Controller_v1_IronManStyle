"""Review-only Draft2020-12 schema checks; isolated jsonschema dependency, no numerics."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[3]
schemas = [json.loads(p.read_text()) for p in (ROOT / "schemas/sim_ready/v2").glob("*.json")]
registry = Registry().with_resources([(s["$id"], Resource.from_contents(s)) for s in schemas])
validators = {s["$id"]: Draft202012Validator(s, registry=registry) for s in schemas}
example = json.loads((ROOT / "examples/sim_ready/v2/messages/session.json").read_text())
count = 0
validators["apex:configuration:2"].validate(example["configuration"])
for pair in example["messages"]:
    request = pair["request"]
    validators["apex:request:2"].validate(request)
    validators["apex:response:2"].validate(pair["response"])
    count += 2
    kind = {
        "load_reference": "reference",
        "initialize": "feedback",
        "step": "feedback",
        "report_application": "application",
    }.get(request["method"])
    if kind:
        validators["apex:" + kind + ":2"].validate(request["args"][0])
        count += 1
print(
    "PASS:",
    count + 1,
    "actual configuration/request/response/body messages validated against Draft2020-12 schemas",
)

profile = json.loads(
    (ROOT / "configs/sim_ready/v2/corrective/upstream_reference_profile.json").read_text()
)
validators["apex:gym_profile:1"].validate(profile)
gym = json.loads((ROOT / "examples/sim_ready/v2/messages/gym_candidate.json").read_text())
for field, kind in (
    ("observation", "gym_observation"),
    ("conversion", "gym_conversion"),
    ("application_incompatibility", "gym_adapter_result"),
    ("target_record", "gym_application"),
    ("retrospective_diagnostic", "gym_interval"),
):
    validators["apex:" + kind + ":1"].validate(gym[field])
print("PASS: 6 actuator profile/message schemas, separately typed from native application history")
