"""Strict derivative loading plus the actual MPC .sample(s_abs) contract."""
import hashlib
import json
import re
from pathlib import Path

import numpy as np

from .track import finite_scalar

COLUMNS = ['s_track_m', 'e_y_ref_m', 'e_psi_ref_rad', 'kappa_ref_1pm', 'v_ref_mps']
SEMANTICS = dict(units='SI', frame='map; Frenet left-positive; radians CCW',
                 progress='installed_apex_track_centerline_arc_length_m',
                 interpolation='periodic_linear_channels_unwrapped_relative_heading',
                 speed='body_longitudinal_mps_zero_nominal_sideslip',
                 acceleration='omitted_total_longitudinal_force_over_mass_target_zero')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_table(csv):
    lines = csv.read_text(encoding='utf-8').splitlines()
    if not lines or lines[0].split(',') != COLUMNS:
        raise ValueError('invalid CSV columns')
    try:
        table = np.loadtxt(csv, delimiter=',', skiprows=1, ndmin=2)
    except (ValueError, IndexError) as error:
        raise ValueError('invalid numeric table') from error
    if table.ndim != 2 or table.shape[1] != 5 or len(table) < 8 or not np.isfinite(table).all():
        raise ValueError('nonfinite or malformed table')
    return table


class MPCReferenceAdapter:
    """Sampling compatibility only; never conveys physical or driving approval.

    Uses planning's unchanged strict loader and unchanged linear interpolation.
    The native MPC file/manifest loader is a different contract, not bypassed or
    relabeled here. No acceleration profile is inferred from velocity gradients.
    """
    def __init__(self, folder, track):
        from ..t5_reference.loader import PlanningReference
        folder = Path(folder)
        manifest = json.loads((folder/'adapter_manifest.json').read_text())
        if manifest.get('schema') != 'apex.planning-adapter/1' or manifest.get('semantics') != SEMANTICS:
            raise ValueError('unsupported adapter schema/semantics')
        if manifest.get('offline_only') is not True or manifest.get('driving_approved') is not False:
            raise ValueError('bundle is not an explicitly unapproved offline artifact')
        if manifest.get('producer_validated_release') is not False:
            raise ValueError('derivative must not claim producer release approval')
        provenance = manifest.get('provenance', {})
        for name in ['original_csv_sha256','original_metadata_sha256','producer_expected_csv_sha256',
                     'original_as_crlf_sha256','normalized_csv_sha256','derivative_csv_sha256']:
            if not isinstance(provenance.get(name),str) or not re.fullmatch('[0-9a-f]{64}',provenance[name]):
                raise ValueError('missing or invalid provenance checksum')
        if provenance['derivative_csv_sha256'] != manifest.get('outputs',{}).get('planning_reference.csv'):
            raise ValueError('inconsistent derivative provenance checksum')
        for name in ['planning_reference.csv', 'planning_reference_meta.json']:
            if manifest.get('outputs', {}).get(name) != sha256((folder/name).read_bytes()):
                raise ValueError('derivative checksum mismatch: '+name)
        identity = manifest.get('track', {})
        if any(identity.get(name) != getattr(track, name) for name in ['track_id','track_hash','boundary_hash']):
            raise ValueError('track/boundary identity mismatch')
        if abs(finite_scalar(identity.get('lap_length_m'))-track.length) > 1e-10:
            raise ValueError('manifest period mismatch')
        metadata = json.loads((folder/'planning_reference_meta.json').read_text())
        if metadata.get('valid') is not True or metadata.get('driving_approved') is not False:
            raise ValueError('metadata must declare format validity and no driving approval')
        if metadata.get('track_id') != track.track_id or metadata.get('semantics') != SEMANTICS:
            raise ValueError('metadata identity/units/sign/interpolation mismatch')
        if metadata.get('provenance') != manifest.get('provenance'):
            raise ValueError('metadata/manifest provenance mismatch')
        if metadata.get('derivative_version') != manifest.get('version'):
            raise ValueError('metadata/manifest version mismatch')
        period = metadata.get('lap_length')
        if isinstance(period, bool) or not isinstance(period,(int,float)) or not np.isfinite(period) or abs(period-track.length)>1e-10:
            raise ValueError('metadata period mismatch')
        table = read_table(folder/'planning_reference.csv')
        if table[0,0] != 0 or np.any(np.diff(table[:,0]) <= 0) or table[-1,0] >= period:
            raise ValueError('invalid endpoint-excluded progress grid')
        if np.max(np.diff(np.r_[table[:,0],period])) > .0501:
            raise ValueError('reference too sparse')
        if np.any(np.abs(table[:,2]) > np.pi) or np.any(np.cos(table[:,2]) <= .2):
            raise ValueError('relative heading invalid or not forward')
        if np.any((table[:,4] < .5) | (table[:,4] > 6.0)):
            raise ValueError('speed outside MPC dynamic model domain [0.5, 6]')
        center_curvature = np.array([track.geometry(s)[3] for s in table[:,0]])
        if np.min(1-center_curvature*table[:,1]) <= .1:
            raise ValueError('invalid Frenet denominator')
        self._reference = PlanningReference.from_csv(folder/'planning_reference.csv',
            track_hash=track.track_hash, boundary_hash=track.boundary_hash)
        self.track, self.length, self.manifest = track, float(period), manifest
        self.validation = dict(integrity_accepted=True, sampling_api_compatible=True,
            speed_domain_compatible=True, physical_safety_approved=False, driving_approved=False)
        self._table = table.copy()
        self._table.flags.writeable = False

    @property
    def table(self):
        return self._table.copy()

    def sample(self, s_abs):
        r = self._reference.at(finite_scalar(s_abs))
        return {**{name:float(r[name]) for name in COLUMNS[1:]}, 'a_ref_mps2':0.0}

    def __call__(self, s_abs):
        return self.sample(s_abs)['v_ref_mps']
