# Copyright: (c) 2026, Dell Technologies
#
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Regression tests for get_powerflex_gateway_host_connection().

Covers the Gen2 object-binding fix (dell/ansible-powerflex#124, issue #156).

utils.get_powerflex_gateway_host_connection() calls conn.add_objects_gen1()
after conn.initialize() so that Gen1-only entities (sds, fault_set,
acceleration_pool, replication_consistency_group, replication_pair) are
available for PFMP 5.x gateways that manage Gen1 (Core 4.5.x) arrays.

On a Gen2 array initialize() has already installed the Gen2 implementations of
the six entities that exist in both generations (system, device,
protection_domain, snapshot_policy, storage_pool, volume). A naive
add_objects_gen1() call re-registers every Gen1 entity and silently downgrades
those six to the Gen1 REST paths, which breaks Gen2 behaviour (e.g. EC volume
statistics fail with "must be a hexadecimal number" / "GenType EC not
supported"). The fix must preserve the Gen2 bindings for the overlapping
entities while still loading the Gen1-only ones, and must not disturb a genuine
Gen1 connection.
"""

from __future__ import absolute_import, division, print_function

__metaclass__ = type

import importlib.util

from unittest.mock import patch

import pytest

# Import the shared utils module only to locate its source file. We deliberately
# do NOT call through this reference: other unit-test modules import
# tests/.../libraries/initial_mock.py, which replaces
# utils.get_powerflex_gateway_host_connection and utils.PowerFlexClient with
# MagicMock() on the shared module object for the whole pytest session. To stay
# hermetic regardless of collection order we load a private, un-mocked copy of
# the module below.
from ansible_collections.dellemc.powerflex.plugins.module_utils.storage.dell \
    import utils as _shared_utils


def _load_fresh_utils():
    """Execute a private copy of utils.py so the function under test is the real
    implementation, never the session-global MagicMock from initial_mock."""
    spec = importlib.util.spec_from_file_location(
        "pf_utils_under_test", _shared_utils.__file__)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


utils = _load_fresh_utils()

pytestmark = pytest.mark.skipif(
    not utils.HAS_POWERFLEX_SDK,
    reason="PyPowerFlex SDK is required for these tests",
)

from PyPowerFlex.objects import gen1, gen2  # noqa: E402

OVERLAPPING = (
    "system", "device", "protection_domain",
    "snapshot_policy", "storage_pool", "volume",
)
GEN1_ONLY = (
    "sds", "fault_set", "acceleration_pool",
    "replication_consistency_group", "replication_pair",
)


def _instance(cls):
    """Build a bare instance of an SDK entity class without running its
    constructor (the constructors need a live client); only the type's module
    path matters to the code under test."""
    return cls.__new__(cls)


class _FakeClient:
    """Minimal stand-in for PyPowerFlex.PowerFlexClient that reproduces the
    real initialize()/add_objects_gen1() binding behaviour."""

    # entities installed by initialize() for the overlapping six; parametrised
    # per test to model a Gen2 vs a Gen1 array.
    overlapping_source = gen2

    def __init__(self, **kwargs):
        self.init_called = False
        self.add_gen1_called = False

    def initialize(self):
        self.init_called = True
        src = type(self).overlapping_source
        self.system = _instance(src.System)
        self.device = _instance(src.Device)
        self.protection_domain = _instance(src.ProtectionDomain)
        self.snapshot_policy = _instance(src.SnapshotPolicy)
        self.storage_pool = _instance(src.StoragePool)
        self.volume = _instance(src.Volume)

    def add_objects_gen1(self):
        self.add_gen1_called = True
        # Re-registers *every* Gen1 entity, overwriting the overlapping six.
        self.system = _instance(gen1.System)
        self.device = _instance(gen1.Device)
        self.protection_domain = _instance(gen1.ProtectionDomain)
        self.snapshot_policy = _instance(gen1.SnapshotPolicy)
        self.storage_pool = _instance(gen1.StoragePool)
        self.volume = _instance(gen1.Volume)
        # Plus the Gen1-only entities that only this call provides.
        self.sds = _instance(gen1.Sds)
        self.fault_set = _instance(gen1.FaultSet)
        self.acceleration_pool = _instance(gen1.AccelerationPool)
        self.replication_consistency_group = _instance(
            gen1.ReplicationConsistencyGroup)
        self.replication_pair = _instance(gen1.ReplicationPair)


class _Gen2Client(_FakeClient):
    overlapping_source = gen2


class _Gen1Client(_FakeClient):
    overlapping_source = gen1


MODULE_PARAMS = {
    "hostname": "gateway.example.com",
    "port": 443,
    "validate_certs": False,
    "username": "admin",
    "password": "secret",  # pragma: allowlist secret
    "timeout": 120,
}


def _connect(client_cls):
    with patch.object(utils, "PowerFlexClient", client_cls):
        return utils.get_powerflex_gateway_host_connection(dict(MODULE_PARAMS))


def test_gen2_overlapping_bindings_are_preserved():
    """On a Gen2 array the overlapping entities must stay Gen2 even though
    add_objects_gen1() tried to overwrite them (the #124 / #156 regression)."""
    conn = _connect(_Gen2Client)

    assert conn.init_called and conn.add_gen1_called
    for attr in OVERLAPPING:
        module = type(getattr(conn, attr)).__module__
        assert module.startswith("PyPowerFlex.objects.gen2"), (
            f"{attr} was downgraded to {module}; expected a Gen2 binding"
        )


def test_gen1_only_entities_are_loaded_on_gen2():
    """The Gen1-only entities must still be available so a PFMP 5.x gateway can
    manage Gen1 arrays; the fix must not drop them."""
    conn = _connect(_Gen2Client)

    for attr in GEN1_ONLY:
        assert hasattr(conn, attr), f"{attr} missing after connection setup"
        module = type(getattr(conn, attr)).__module__
        assert module.startswith("PyPowerFlex.objects.gen1")


def test_gen1_array_is_not_forced_to_gen2():
    """On a genuine Gen1 array the overlapping entities must remain Gen1 — the
    fix only preserves bindings that initialize() set to Gen2, so it must not
    disturb a Gen1 connection."""
    conn = _connect(_Gen1Client)

    for attr in OVERLAPPING:
        module = type(getattr(conn, attr)).__module__
        assert module.startswith("PyPowerFlex.objects.gen1"), (
            f"{attr} unexpectedly bound to {module} on a Gen1 array"
        )
    for attr in GEN1_ONLY:
        assert hasattr(conn, attr)
