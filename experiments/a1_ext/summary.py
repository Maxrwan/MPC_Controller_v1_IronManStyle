"""Compact readable views of measured populations; no fabricated quantile sums."""


def render(result):
    rows = [
        "# Consolidated A1 benchmark",
        "",
        "Configurations: " + ", ".join(result["configurations"]) + ".",
        "",
        "Identified Raspberry Pi observations."
        if result["Raspberry_Pi_identified"]
        else "No identified Pi claim.",
        "",
        "All times below are descriptive. Failures and unavailable populations remain in JSON.",
        "",
    ]
    for mode, field in [
        ("preparation", "successful_preparation"),
        ("solve", "invocation_wall"),
        ("complete", "joint_ready"),
        ("postprocessing", "wall"),
    ]:
        block = result.get(mode, {})
        if "summaries" not in block:
            continue
        rows += [
            "## " + mode,
            "",
            "| Population | n | Failures | Mean / median / max [ms] |",
            "|---|---:|---:|---:|",
        ]
        for name, value in block["summaries"].items():
            d = value[field]
            failures = value.get("failures", value.get("attempted", 0) - value.get("successful", 0))
            times = " / ".join(
                "unavailable" if d.get(k) is None else f"{1000 * d[k]:.5g}"
                for k in ("mean_s", "median_s", "maximum_s")
            )
            rows.append(f"| {name} | {d['count']} | {failures} | {times} |")
        rows += [""]
    if result.get("optional_jit_status"):
        rows += [
            "Optional JIT status: " + str(result["optional_jit_status"].get("status")) + ".",
            "",
        ]
    if result.get("complete", {}).get("optional_jit_unavailable"):
        rows += ["JIT unavailable at target: " + result["complete"]["optional_jit_unavailable"], ""]
    rows += [
        "Initialization/compilation and nested profiles are separate in benchmark_summary.json.",
        (
            "Joint traces are genuine calls, not sums of component quantiles. "
            "No adoption or realtime qualification."
        ),
    ]
    return "\n".join(rows) + "\n"
