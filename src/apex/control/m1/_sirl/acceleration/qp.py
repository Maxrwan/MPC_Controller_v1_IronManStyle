"""Small mathematical QP backend, independent of the controller's optimization backend."""

import numpy as np
import osqp
from scipy import sparse


def solve_qp(p, q, a, lower, upper):
    solver = osqp.OSQP()
    solver.setup(
        P=sparse.csc_matrix(p),
        q=q,
        A=sparse.csc_matrix(a),
        l=lower,
        u=upper,
        verbose=False,
        eps_abs=2e-9,
        eps_rel=2e-9,
        max_iter=20000,
        polishing=True,
    )
    r = solver.solve(raise_error=False)
    if r.info.status_val != 1 or r.x is None or not np.isfinite(r.x).all():
        raise ValueError("Acceleration QP rejected: " + r.info.status)
    return r.x, dict(
        status=r.info.status, iterations=r.info.iter, solver_run_time_s=r.info.run_time
    )
