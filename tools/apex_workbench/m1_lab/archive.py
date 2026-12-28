"""Read-only replay bindings for the accepted HF-FINAL evidence."""

import json
from dataclasses import dataclass
from functools import lru_cache
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from .higher_fidelity.readback import read_rows
from .replay import GAMMA_ONE, Recording
from .sandbox import ROOT

DOCS = ROOT / "docs/workbench_m1_lab"
CONTINUED = DOCS / "hf_final_continued"
ORIGINAL = DOCS / "hf_final_evidence"
EXPERIMENT_C = DOCS / "hf_w3_experiment_c"
PAIR = ("4-final-lap", "5-v2-lap")
CONTINUATION = "10b227236b8f0cc7d0e5c5bc6d47c31cc13795d2"


@dataclass(frozen=True)
class Source:
    label: str
    folder: Path
    journal: str
    revision: str
    disposition: str


SOURCES = {
    "5-v2-lap": Source(
        "Matched V2 · completed full lap", CONTINUED, "5-v2-lap.jsonl.gz", CONTINUATION,
        "Matched control in the verified HF-FINAL pair.",
    ),
    "4-final-lap": Source(
        "C2-FINAL · completed full lap", CONTINUED, "4-final-lap.jsonl.gz", CONTINUATION,
        "Qualified synthetic open-AWD reference in the verified HF-FINAL pair.",
    ),
    "C2-SPOOL-retained": Source(
        "C2-SPOOL · historical activation failure", EXPERIMENT_C, "2_C2_3s.jsonl.gz",
        "3a5d4fd51f3e0423a1ce2a2bde1682c818829142",
        "Historical stress case. Native plan 2 activation rejected on state mismatch.",
    ),
    "1-open-smoke": Source(
        "C2-OPEN · corrective smoke", ORIGINAL, "1-open-smoke.jsonl.gz",
        "100f523b1bd10e21ab89d7f1787368eba8ce61b2",
        "3 s physical trace accepted retrospectively. The original terminal serializer failure "
        "and formal STOP remain in the journal.",
    ),
}


def expected_checksum(folder, name):
    lines = (folder / "CHECKSUMS.sha256").read_text().splitlines()
    entries = (line.split(maxsplit=1) for line in lines)
    checksums = {filename: digest for digest, filename in entries}
    return checksums[name]


def verify_file(folder, name):
    path = folder / name
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected_checksum(folder, name):
            raise ValueError(f"Retained evidence checksum mismatch for {name}")
    return path


def archive_parts(source):
    if source.folder != CONTINUED:
        return [source.journal], expected_checksum(source.folder, source.journal)
    index = verify_file(CONTINUED, "journal_archives.json")
    entries = json.loads(index.read_text())
    manifest = next(row for row in entries if row["journal"] == source.journal)
    return manifest["parts"], manifest["gzip_sha256"]


def source_for_upload(data):
    """Recognize exact archival bytes; uploaded names and metadata confer no provenance."""
    digest = sha256(data).hexdigest()
    for key, source in SOURCES.items():
        if digest == archive_parts(source)[1]:
            return key
    raise ValueError("File bytes differ from all four published gzip journals. "
                     "For the split C2-FINAL lap, concatenate the three gzip parts in order.")


def archive_rows(source):
    parts, expected = archive_parts(source)
    if len(parts) == 1:
        path = verify_file(source.folder, parts[0])
        if expected_checksum(source.folder, parts[0]) != expected:
            raise ValueError("The archive index and journal checksum differ")
        yield from read_rows(path)
        return
    # Repository transfer splits one gzip member across these files. Reassemble
    # in disposable space so the existing evidence reader sees the original stream.
    with TemporaryDirectory(prefix="apex-wb-archive-") as folder:
        combined = Path(folder) / source.journal
        checksum = sha256()
        with combined.open("wb") as output:
            for part in parts:
                with (source.folder / part).open("rb") as stream:
                    for block in iter(lambda: stream.read(1024 * 1024), b""):
                        checksum.update(block)
                        output.write(block)
        if checksum.hexdigest() != expected:
            raise ValueError("Reassembled SlipX lap checksum mismatch")
        yield from read_rows(combined)


def _record_interval(record, row):
    """Reuse the true endpoint stage selected by the verified evidence readback."""
    if row["mode"] != "A_constrained_body_force":
        raise ValueError("Archived interval is outside the exact-native Mode A contract")
    stage = row["substeps"][-1]["stages"][-1]
    if stage["fraction"] != 1 or stage["status"] != "ok":
        raise ValueError("Archived SlipX interval has no accepted poststep stage")
    record.add_wheel_sample(dict(
        t=row["end_ns"], stage=stage, steer_rad=row["steer_rad"],
        world=row["world"], truth=row["truth"],
        requested_body_force_n=row["requested_body_force_n"],
    ))


@lru_cache(maxsize=4)
def load(key):
    source = SOURCES[key]
    record = Recording(key)
    initial_diagnostic = None
    for row in archive_rows(source):
        event = row["event"]
        if event == "slipx_interval":
            _record_interval(record, row)
        elif event == "slipx_latch_preflight":
            if row["t"] == 0 and row["stage"]["status"] == "ok":
                initial_diagnostic = row
        else:
            record.append(row)
            if event == "slipx_initial" and initial_diagnostic:
                preflight = initial_diagnostic
                record.add_wheel_sample(dict(
                    t=0, stage=preflight["stage"],
                    steer_rad=[preflight["native"][0], preflight["native"][0], 0.0, 0.0],
                    requested_body_force_n=(
                        record.plant_parameters["mass_kg"] * preflight["native"][1]
                    ),
                ))
    if not record.states or record.planning_sha256 != GAMMA_ONE:
        raise ValueError("Archive lacks gamma-1 state and reference binding")
    published = analysis()["traces"][key]
    if (len(record.applications) != published["applied_count"]
            or len(record.activations) != published["activation_count"]):
        raise ValueError("Native replay counts differ from the verified archive readback")
    return record


@lru_cache(maxsize=1)
def analysis():
    """Use the published HF-FINAL readback for scientific metrics and support."""
    return json.loads(verify_file(CONTINUED, "analysis.json").read_text())
