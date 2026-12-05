"""Run only the exact tabular ownership regression, without scientific imports."""

import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path('/private/tmp/apex-v2-final-contract-20261204')
OUT = Path(__file__).parent
REV = 'a21a32541b6cbbe3be6e3cfc4fcac486755b568a'
OLD = '74623201a56aa3292f88c371996ff7221ff8c20b'
guard = Path('/Users/marwansaber/Grad_proj/The_Project_PREP/MPC_Controller_v1_IronManStyle/results/sirl_w1_b/MEASURED_ACTIVE')
assert not guard.exists(), 'Live SIRL exclusion remains active'
sys.path.insert(0, str(ROOT / 'scripts'))
from threading_study.config import configure_accelerate

native = configure_accelerate(1)
import numpy as np
import pandas as pd


def blob(revision, path):
    return subprocess.check_output(['git', 'show', revision + ':' + path], cwd=ROOT)


def extract(source, name, namespace):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(nodes) == 1
    exec(compile(ast.Module(body=nodes, type_ignores=[]), name, 'exec'), namespace)
    return namespace[name]


namespace = dict(np=np, pd=pd, STATE_NAMES=('vx', 'vy', 'r', 'e_psi', 's_abs', 'e_y'))
extract(blob(REV, 'src/apex/coordinates/angles.py'), 'wrap_angle', namespace)
from math import isfinite, pi
namespace.update(isfinite=isfinite, pi=pi)
test_source = blob(REV, 'tests/unit/test_task007c_physics.py')
test = extract(test_source, 'test_homogeneous_float_truth_is_owned_before_heading_unwrap', namespace)
old_source = blob(OLD, 'scripts/task007c_resume/physics.py')
extract(old_source, 'prediction_errors', namespace)
try:
    test()
except ValueError as error:
    assert str(error) == 'assignment destination is read-only'
    original_failure = str(error)
else:
    raise AssertionError('Original homogeneous-float failure was not reproduced')
new_source = blob(REV, 'scripts/task007c_resume/physics.py')
extract(new_source, 'prediction_errors', namespace)
test()
result = dict(
    classification='INDEPENDENT_EXACT_SOURCE_TABULAR_OWNERSHIP_REGRESSION',
    reviewed_revision=REV,
    original_readonly_failure_reproduced=original_failure,
    corrected_exact_regression_passed=True,
    exact_input_frame_preservation_verified=True,
    six_channel_fourth_step_and_no_extrapolation_assertions_passed=True,
    pandas_version=pd.__version__,
    numpy_version=np.__version__,
    native=native,
    source_sha256={
        'scripts/task007c_resume/physics.py':hashlib.sha256(new_source).hexdigest(),
        'tests/unit/test_task007c_physics.py':hashlib.sha256(test_source).hexdigest(),
    },
    no_scientific_execution=True,
    no_optimizer_reference_preprocessing_plant_or_propagation_imports=True,
)
(OUT / 'tabular_probe.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
