# Copyright (c) Dell Inc. or its subsidiaries. All Rights Reserved.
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

These tests are self-contained: they do not import the PyPowerFlex SDK (which is
not installed in the ansible-test units environment). The code under test only
inspects ``type(obj).__module__`` to decide which bindings to preserve, so the
fakes below carry the real SDK module paths on their types and nothing more.
"""

from __future__ import absolute_import, division, print_function

__metaclass__ = type

import importlib.util

from unittest.mock import patch

# Import the shared utils module only to locate its source file. We deliberately
# do NOT call through this reference: other unit-test modules import
# tests/.../libraries/initial_mock.py, which replaces
# utils.get_powerflex_gateway_host_connection and utils.PowerFlexClient with
# MagicMock() on the shared module object for the whole pytest session. Loading a
# private, un-mocked copy keeps these tests hermetic regardless of collection
# order, and lets us force HAS_POWERFLEX_SDK on even when the SDK is absent.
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


OVERLAPPING = (
    "system", "device", "protection_domain",
    "snapshot_policy", "storage_pool", "volume",
)
GEN1_ONLY = (
    "sds", "fault_set", "acceleration_pool",
    "replication_consistency_group", "replication_pair",
)


def _entity(module_name):
    """Build a fake SDK entity whose type reports the given dotted module path.

    The fix keys off ``type(obj).__module__.startswith('PyPowerFlex.objects.gen2')``,
    so faithfully reproducing that attribute is all that is required — no real
    PyPowerFlex import."""
    entity_type = type("Entity", (), {})
    entity_type.__module__ = module_name
    return entity_type()


def _gen2(entity):
    return _entity("PyPowerFlex.objects.gen2.%s" % entity)


def _gen1(entity):
    return _entity("PyPowerFlex.objects.gen1.%s" % entity)


class _FakeClient:
    """Stand-in for PyPowerFlex.PowerFlexClient reproducing the real
    initialize()/add_objects_gen1() binding behaviour. ``overlapping_source``
    selects whether initialize() installs Gen2 or Gen1 bindings for the
    overlapping entities (i.e. a Gen2 vs a Gen1 array)."""

    overlapping_source = _gen2

    def __init__(self, **kwargs):
        self.init_called = False
        self.add_gen1_called = False

    def initialize(self):
        self.init_called = True
        make = type(self).overlapping_source
        for attr in OVERLAPPING:
            setattr(self, attr, make(attr))

    def add_objects_gen1(self):
        self.add_gen1_called = True
        # Re-registers *every* Gen1 entity, overwriting the overlapping six.
        for attr in OVERLAPPING:
            setattr(self, attr, _gen1(attr))
        # Plus the Gen1-only entities that only this call provides.
        for attr in GEN1_ONLY:
            setattr(self, attr, _gen1(attr))


class _Gen2Client(_FakeClient):
    overlapping_source = staticmethod(_gen2)


class _Gen1Client(_FakeClient):
    overlapping_source = staticmethod(_gen1)


MODULE_PARAMS = {
    "hostname": "gateway.example.com",
    "port": 443,
    "validate_certs": False,
    "username": "admin",
    "password": "secret",  # pragma: allowlist secret
    "timeout": 120,
}


def _connect(client_cls):
    utils = _load_fresh_utils()
    with patch.object(utils, "HAS_POWERFLEX_SDK", True), \
            patch.object(utils, "PowerFlexClient", client_cls, create=True):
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


class _LegacyClient(_FakeClient):
    """Older SDK client that has no add_objects_gen1() method."""

    def __getattribute__(self, name):
        if name == "add_objects_gen1":
            raise AttributeError(name)
        return object.__getattribute__(self, name)


class _PartialGen2Client(_Gen2Client):
    """Gen2 client whose initialize() does not bind every overlapping entity."""

    def initialize(self):
        super().initialize()
        del self.volume


def test_characterize_connection_returns_none_without_sdk():
    utils = _load_fresh_utils()
    with patch.object(utils, "HAS_POWERFLEX_SDK", False):
        assert utils.get_powerflex_gateway_host_connection(
            dict(MODULE_PARAMS)) is None


def test_characterize_connection_skips_gen1_load_when_unsupported():
    conn = _connect(_LegacyClient)

    assert conn.init_called and not conn.add_gen1_called
    for attr in GEN1_ONLY:
        assert not hasattr(conn, attr)


def test_characterize_connection_ignores_unbound_overlapping_entity():
    conn = _connect(_PartialGen2Client)

    assert type(conn.volume).__module__.startswith("PyPowerFlex.objects.gen1")
    for attr in OVERLAPPING[:-1]:
        assert type(getattr(conn, attr)).__module__.startswith(
            "PyPowerFlex.objects.gen2")
