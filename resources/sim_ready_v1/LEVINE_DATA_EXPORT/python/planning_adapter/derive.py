"""Deterministic, separately versioned derivatives; upstream files never change."""
import json
from pathlib import Path
import numpy as np

from .reference import COLUMNS, SEMANTICS, read_table, sha256


def create_bundle(csv, metadata_path, output, track, *, version, constant_speed=None):
    csv, metadata_path, output = Path(csv), Path(metadata_path), Path(output)
    if not isinstance(version,str) or not version.strip():
        raise ValueError('explicit derivative version required')
    raw, meta_raw = csv.read_bytes(), metadata_path.read_bytes()
    metadata = json.loads(meta_raw)
    if metadata.get('format_version') != 1 or metadata.get('columns') != COLUMNS or metadata.get('valid') is not True:
        raise ValueError('unsupported or producer-invalid source')
    if any(metadata.get(k) != getattr(track,k) for k in ['track_id','track_hash','boundary_hash']):
        raise ValueError('source track identity mismatch')
    if not np.isfinite(metadata['lap_length']) or abs(metadata['lap_length']-track.length)>1e-6:
        raise ValueError('source lap length differs beyond recorded rounding')
    normalized = raw.replace(b'\r\n',b'\n')
    if b'\r' in normalized:
        raise ValueError('unsupported newline representation')
    expected = metadata.get('csv_sha256')
    crlf_hash = sha256(normalized.replace(b'\n',b'\r\n'))
    if expected not in {sha256(raw),sha256(normalized),crlf_hash}:
        raise ValueError('unexplained producer checksum mismatch; not a newline-only issue')
    table = read_table(csv)
    if len(table) != metadata['n_points'] or table[0,0] != 0 or np.any(np.diff(table[:,0])<=0) or table[-1,0]>=metadata['lap_length']:
        raise ValueError('invalid source progress or count')
    if constant_speed is not None:
        if isinstance(constant_speed,bool) or constant_speed != 1.0:
            raise ValueError('this phase authorizes only the 1.0 m/s offline candidate')
        lines = normalized.decode('utf-8').splitlines()
        normalized = ('\n'.join([lines[0]]+[','.join(line.split(',')[:4]+['1.000000']) for line in lines[1:]])+'\n').encode()
    provenance = dict(original_csv_sha256=sha256(raw), original_metadata_sha256=sha256(meta_raw),
        producer_expected_csv_sha256=expected, original_as_crlf_sha256=crlf_hash,
        normalized_csv_sha256=sha256(raw.replace(b'\r\n',b'\n')),
        derivative_csv_sha256=sha256(normalized), source_lap_length_m=metadata['lap_length'],
        installed_lap_length_m=track.length, period_correction_m=track.length-metadata['lap_length'],
        geometry_columns_unchanged=True, line_endings='LF',
        speed_transformation='unchanged' if constant_speed is None else 'constant_1.0_mps_offline_only')
    derivative_meta = dict(format_version=1, columns=COLUMNS, n_points=len(table), lap_length=track.length,
        track_id=track.track_id, track_hash=track.track_hash, boundary_hash=track.boundary_hash,
        valid=True, problems=[], csv_sha256=sha256(normalized), derivative_version=version,
        driving_approved=False, producer_validated_release=False, semantics=SEMANTICS,
        validation_scope='integrity and structural validity only; no inherited T6/physical approval',
        producer_assumptions=dict(margin=metadata.get('margin'), vehicle_limits=metadata.get('vehicle_limits'),
                                  vehicle_config_hash=metadata.get('vehicle_config_hash')),
        provenance=provenance)
    meta_bytes = (json.dumps(derivative_meta,indent=2,sort_keys=True)+'\n').encode()
    manifest = dict(schema='apex.planning-adapter/1', version=version, offline_only=True,
        driving_approved=False, producer_validated_release=False, semantics=SEMANTICS,
        track=dict(track_id=track.track_id,track_hash=track.track_hash,boundary_hash=track.boundary_hash,lap_length_m=track.length),
        provenance=provenance, outputs={'planning_reference.csv':sha256(normalized),
                                       'planning_reference_meta.json':sha256(meta_bytes)})
    # Refuse replacement, including a previous derivative; a new version needs a new folder.
    output.mkdir(parents=True,exist_ok=False)
    (output/'planning_reference.csv').write_bytes(normalized)
    (output/'planning_reference_meta.json').write_bytes(meta_bytes)
    (output/'adapter_manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    return manifest
