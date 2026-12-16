"""Workbench-ready channel lifecycle with atomic reference composition and explicit evidence."""

from copy import deepcopy
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from ..config import identity

UNITS = {"lateral": "m", "velocity": "m^2/s^2", "acceleration": "m/s^2"}


@dataclass(frozen=True)
class ReferenceBundle:
    reference: object
    reference_id: str
    nominal_provider_id: str
    original_target_id: str
    fields: object = None
    kinematic_id: str = ""


@dataclass(frozen=True)
class ChannelUpdate:
    weights: tuple
    status: str
    metrics: dict
    mask: tuple = ()
    diagnostic_only: bool = False


@dataclass(frozen=True)
class Evaluation:
    retain: bool
    controller_id: str
    reference_id: str
    record_ids: tuple
    independent_gates_passed: bool
    reproducible: bool
    metrics: dict
    scope: str = "controlled_offline_scientific"


class LearningSession:
    """Composition and evidence are supplied by narrow adapters, never a browser approximation."""

    def __init__(
        self,
        original,
        original_id,
        controller_id,
        bases,
        compose,
        preparers,
        *,
        disabled_bundle,
    ):
        if set(bases) != set(UNITS) or not original_id or not controller_id:
            raise ValueError(
                "Original/controller identities and all three distinct channels required"
            )
        for name, b in bases.items():
            if b.spec["coefficient_units"] != UNITS[name]:
                raise ValueError("Channel coefficient units differ")
        self.original, self.original_id, self.controller_id = original, original_id, controller_id
        self._bases = dict(bases)
        self._compose = compose
        self._preparers = dict(preparers)
        self._weights = {n: tuple(np.zeros(b.count)) for n, b in bases.items()}
        self._enabled = dict.fromkeys(UNITS, False)
        self._frozen = dict.fromkeys(UNITS, False)
        if (
            disabled_bundle.reference is not original
            or disabled_bundle.original_target_id != original_id
        ):
            raise ValueError("M1 requires the exact nominal disabled bundle")
        self._disabled_bundle = disabled_bundle
        self._bundle = disabled_bundle
        self._observed = {}
        self._pending = {}
        self._history = []
        self._checkpoints = []
        self._record("initialize")

    def _build(self, weights, enabled, bases):
        if not any(enabled.values()):
            return self._disabled_bundle
        bundle = self._compose(
            MappingProxyType(weights), MappingProxyType(enabled), MappingProxyType(bases)
        )
        if (
            not isinstance(bundle, ReferenceBundle)
            or not bundle.reference_id
            or not bundle.nominal_provider_id
            or bundle.original_target_id != self.original_id
        ):
            raise ValueError("Composed reference identity/immutable target failed")
        if (
            hasattr(self, "_bundle")
            and bundle.nominal_provider_id != self._bundle.nominal_provider_id
            and any(weights["acceleration"])
        ):
            raise ValueError(
                "Nominal provider changed; explicitly reset acceleration weights first"
            )
        return bundle

    def _record(self, action, **detail):
        self._history.append(
            dict(
                action=action,
                controller_id=self.controller_id,
                original_target_id=self.original_id,
                reference_id=self._bundle.reference_id,
                nominal_provider_id=self._bundle.nominal_provider_id,
                weights=deepcopy(self._weights),
                enabled=self._enabled.copy(),
                frozen=self._frozen.copy(),
                basis_ids={n: b.id for n, b in self._bases.items()},
                **deepcopy(detail),
            )
        )

    def _install(self, weights, enabled, bases, bundle, action, *, frozen=None, **details):
        self._checkpoints.append(
            (
                self._weights.copy(),
                self._enabled.copy(),
                self._frozen.copy(),
                self._bases.copy(),
                self._bundle,
            )
        )
        self._weights, self._enabled, self._bases, self._bundle = weights, enabled, bases, bundle
        if frozen is not None:
            self._frozen = dict(frozen)
        self._pending.clear()
        self._record(action, **details)

    def register_preparer(self, channel, adapter):
        if channel not in UNITS or not callable(adapter):
            raise ValueError("Explicit channel preparation adapter required")
        self._preparers[channel] = adapter
        self._pending.clear()
        self._record("register_preparer", channel=channel)

    def save_checkpoint(self, path):
        from ..history import write

        write(
            path,
            dict(
                schema="apex.sirl.channels/1",
                original_target_id=self.original_id,
                state=self.state(),
                history=self.history(),
            ),
        )

    def restore_checkpoint(self, path):
        import json
        from pathlib import Path

        record = json.loads(Path(path).read_text())
        state = record["state"]
        if (
            record.get("schema") != "apex.sirl.channels/1"
            or record["original_target_id"] != self.original_id
            or state["controller_id"] != self.controller_id
            or state["basis_ids"] != {n: b.id for n, b in self._bases.items()}
            or state["units"] != UNITS
        ):
            raise ValueError("Checkpoint identity/basis/units differ; explicit reset required")
        if (
            set(state["enabled"]) != set(UNITS)
            or set(state["frozen"]) != set(UNITS)
            or any(
                type(v) is not bool for v in [*state["enabled"].values(), *state["frozen"].values()]
            )
        ):
            raise ValueError("Invalid checkpoint channel controls")
        weights = {n: tuple(self._bases[n].weights(state["weights"][n])) for n in UNITS}
        if any(state["enabled"].values()) or any(any(values) for values in weights.values()):
            raise ValueError("M1 accepts only disabled nominal checkpoints")
        bundle = self._build(weights, state["enabled"], self._bases)
        if (bundle.reference_id, bundle.nominal_provider_id) != (
            state["reference_id"],
            state["nominal_provider_id"],
        ):
            raise ValueError("Checkpoint reference cannot be reconstructed")
        self._install(
            weights,
            dict(state["enabled"]),
            self._bases.copy(),
            bundle,
            "restore",
            frozen=state["frozen"],
            source_history=record["history"],
        )

    def observations(self, update_id):
        return deepcopy(self._observed[update_id])

    def state(self):
        return dict(
            controller_id=self.controller_id,
            reference_id=self._bundle.reference_id,
            nominal_provider_id=self._bundle.nominal_provider_id,
            weights=deepcopy(self._weights),
            enabled=self._enabled.copy(),
            frozen=self._frozen.copy(),
            basis_ids={n: b.id for n, b in self._bases.items()},
            units=UNITS.copy(),
        )

    def references(self):
        return self.original, self._bundle.reference

    def history(self):
        return deepcopy(self._history)

    def basis_contributions(self, channel, stations=None):
        basis = self._bases[channel]
        stations = basis.grid if stations is None else stations
        weights = (
            np.asarray(self._weights[channel]) if self._enabled[channel] else np.zeros(basis.count)
        )
        return (basis.evaluate(stations) * weights).copy()

    def fields(self):
        return deepcopy(self._bundle.fields)

    def enable(self, channel, enabled):
        if channel not in UNITS or not isinstance(enabled, bool):
            raise ValueError("Explicit channel and boolean required")
        flags = {**self._enabled, channel: enabled}
        if enabled:
            raise ValueError("M1 learning activation is unavailable")
        bundle = self._build(self._weights, flags, self._bases)
        self._install(
            self._weights.copy(), flags, self._bases.copy(), bundle, "enable", channel=channel
        )

    def freeze(self, channel, frozen=True):
        if channel not in UNITS or not isinstance(frozen, bool):
            raise ValueError("Explicit channel freeze required")
        self._frozen[channel] = frozen
        self._pending.clear()
        self._record("freeze", channel=channel)

    def reset(self, channel, basis=None):
        if self._frozen[channel]:
            raise ValueError("Unfreeze channel before explicit reset")
        bases = self._bases.copy()
        if basis is not None:
            if basis.spec["coefficient_units"] != UNITS[channel]:
                raise ValueError("Reset cannot change coefficient units")
            bases[channel] = basis
        weights = {**self._weights, channel: tuple(np.zeros(bases[channel].count))}
        bundle = self._build(weights, self._enabled, bases)
        self._install(
            weights,
            self._enabled.copy(),
            bases,
            bundle,
            "reset",
            channel=channel,
            coefficient_transfer=False,
        )

    def rollback(self):
        if not self._checkpoints:
            raise ValueError("No accepted reference checkpoint")
        self._weights, self._enabled, self._frozen, self._bases, self._bundle = (
            self._checkpoints.pop()
        )
        self._pending.clear()
        self._record("rollback")

    def prepare_update(self, channel, observations=None, **kwargs):
        if not self._enabled[channel] or self._frozen[channel]:
            raise ValueError("Channel disabled or frozen")
        parent = self._bundle.reference_id
        try:
            if channel not in self._preparers:
                raise ValueError("Channel preparation adapter is not registered")
            result = self._preparers[channel](self.state(), observations, **kwargs)
            if not isinstance(result, ChannelUpdate):
                raise ValueError("Channel adapter must return ChannelUpdate")
            values = tuple(self._bases[channel].weights(result.weights))
            weights = {**self._weights, channel: values}
            bundle = (
                self._bundle
                if values == self._weights[channel]
                else self._build(weights, self._enabled, self._bases)
            )
            key = identity(
                dict(
                    channel=channel,
                    parent=parent,
                    basis=self._bases[channel].id,
                    weights=values,
                    diagnostic=result.diagnostic_only,
                )
            )
            self._observed[key] = deepcopy(observations)
            self._pending[key] = (channel, parent, values, bundle, deepcopy(result))
            self._record(
                "prepare",
                channel=channel,
                update_id=key,
                status=result.status,
                metrics=result.metrics,
            )
            return dict(
                update_id=key,
                status=result.status,
                weights=values,
                mask=result.mask,
                metrics=deepcopy(result.metrics),
                reference=bundle.reference,
                reference_id=bundle.reference_id,
                diagnostic_only=result.diagnostic_only,
            )
        except (ValueError, RuntimeError) as error:
            self._record("rejected", channel=channel, reason=str(error))
            return dict(
                update_id=None,
                status="REJECTED",
                reason=str(error),
                reference=self._bundle.reference,
                reference_id=parent,
            )

    def evaluate_update(self, update_id, evidence):
        channel, parent, values, bundle, result = self._pending[update_id]
        if (
            not isinstance(evidence, Evaluation)
            or evidence.controller_id != self.controller_id
            or evidence.reference_id != bundle.reference_id
            or parent != self._bundle.reference_id
        ):
            raise ValueError("Evaluation/controller/reference lineage differs")
        retain = bool(
            evidence.retain
            and evidence.independent_gates_passed
            and evidence.reproducible
            and len(set(evidence.record_ids)) >= 2
            and all(evidence.record_ids)
            and evidence.scope == "controlled_offline_scientific"
            and not result.diagnostic_only
            and result.status == "PREPARED"
            and not self._frozen[channel]
            and self._enabled[channel]
        )
        if retain:
            self._install(
                {**self._weights, channel: values},
                self._enabled.copy(),
                self._bases.copy(),
                bundle,
                "retained",
                channel=channel,
                evaluation=evidence.metrics,
            )
        else:
            del self._pending[update_id]
            self._record(
                "rejected",
                channel=channel,
                evaluation=evidence.metrics,
                diagnostic_only=result.diagnostic_only,
            )
        return dict(
            retained=retain,
            reference_id=self._bundle.reference_id,
            metrics=deepcopy(evidence.metrics),
        )
