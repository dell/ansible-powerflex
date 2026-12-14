.. Copyright (C) 2022-2026 Dell Inc. or its subsidiaries. All Rights Reserved.

===============================
Dellemc.PowerFlex Change Logs
===============================

.. contents:: Topics

v3.2.1
======

Release Summary
---------------

This release fixes the PowerFlex Gen2 SDK object bindings used by the v2 modules and includes dependency security updates.

Security Fixes
--------------

- Added minimum versions of the urllib3 (2.8.0) and certifi (2026.10.23) Python dependencies to address vulnerabilities reported by dependency scanning.

Bugfixes
--------

- module_utils - Loading the Gen1 SDK objects for cross-generation support no longer overwrites the Gen2 object bindings (``system``, ``device``, ``protection_domain``, ``snapshot_policy``, ``storage_pool``, ``volume``) on PowerFlex Gen2 (Core 5.x) arrays. This fixes Gen2 module failures such as ``volume_v2`` statistics on EC volumes and ``storagepool_v2``, ``protection_domain_v2``, ``device_v2``, ``snapshot_v2`` and ``thin_clone`` operations (https://github.com/dell/ansible-powerflex/issues/124).

v3.2.0
======

Release Summary
---------------

This release adds the storage_node module for PowerFlex Gen2 storage node management, extends the info_v2 module with storage_node discovery, adds three new Gen2 roles (powerflex_common_v2, powerflex_provisioning_v2, powerflex_system_v2), extends the force parameter of replication_consistency_group to failover operations, and includes bugfixes and security hardening.

Minor Changes
-------------

- Added the ``powerflex_common_v2`` role providing automatic PowerFlex Gen2 version detection, module compatibility validation, and graceful degradation on Gen1 systems. It is a prerequisite for the ``powerflex_provisioning_v2`` and ``powerflex_system_v2`` roles.
- Added the ``powerflex_provisioning_v2`` role for Gen2 infrastructure provisioning, including volume lifecycle management and snapshot/thin clone workflows.
- Added the ``powerflex_system_v2`` role for Gen2 system-level configuration validation, diagnostics, and system queries.
- Added the ``storage_node`` gather_subset to the ``info_v2`` module for bulk storage node discovery.
- Added the ``storage_node`` module to manage PowerFlex Gen2 storage nodes. The module supports querying storage node details by name or ID, adding and removing IP addresses with role assignment, changing IP roles, updating device pathnames, and renaming a storage node. Storage node creation and deletion are not supported.
- Extended the ``force`` parameter of the ``replication_consistency_group`` module to also apply to failover operations, matching the existing behavior for switchover. Added state-transition validation and a wait for initial-copy completion before failover/switchover operations, with ``force`` available to bypass the wait when needed.
- Added support for PowerFlex 5.1 PFMP 5.1 Core 4.5.6 Gen1 arrays. Updated module compatibility checks to use the underlying Core/MDM version instead of the PFMP gateway API version, allowing Gen1 modules to run against PFMP 5.x gateways managing Gen1 (Core 4.5.x) arrays.
- Updated minimum supported ansible-core version to 2.16.0 for compatibility with Ansible Automation Platform 2.4 lifecycle and Python 3.12.

Security Fixes
--------------

- Replaced hardcoded credentials in example playbooks, role READMEs, and Molecule test files with ``lookup('env', ...)`` based credential resolution to avoid accidental credential exposure in git history.
- Resolved Checkmarx-flagged hardcoded password findings in unit tests by generating credentials at runtime instead of using literal values.

Bugfixes
--------

- sdt - deleting an SDT that has already been removed is now idempotent and reports ``changed=false`` instead of failing.
- storagepool_v2 - added validation to reject empty or whitespace-only ``storage_pool_name`` and ``storage_pool_new_name`` values, matching the existing behavior of the ``storagepool`` module.

New Modules
-----------

- dellemc.powerflex.storage_node - Manage storage node on Dell PowerFlex 5.x

v3.1.0
======

Release Summary
---------------

This release adds the device_group and thin_clone modules for PowerFlex Gen2, along with CI and code quality improvements.

Minor Changes
-------------

- Added the ``device_group`` module to manage existing PowerFlex Gen2 device groups. The module supports getting device group details by name or ID, renaming a device group, updating spare node and spare device counts, and querying usable capacity. Device group creation and deletion are not supported.
- Added the ``thin_clone`` module to create thin clones from a source volume or a read-only snapshot on PowerFlex 5.x Gen2 systems. This module is creation-only; ongoing management of the resulting thin clone is handled by the ``volume`` module.
- Fixed sanity and lint issues in info_v2 module.
- Updated GitHub Actions workflow for improved CI stability.

New Modules
-----------

- dellemc.powerflex.device_group - Manage Device Groups on Dell PowerFlex Gen2
- dellemc.powerflex.thin_clone - Create Thin Clones on Dell PowerFlex 5.x (Gen2)

v3.0.0
======

Release Summary
---------------

This release extends support for existing modules and roles from PowerFlex Gen1 to PowerFlex Gen2.

Minor Changes
-------------

- Added support for executing activemq, lia, mdm and tb roles on PowerFlex Gen2.
- Added support for executing mdm_cluster, nvme_host, sdc, sdt and snapshot_policy modules on PowerFlex Gen2.

Deprecated Features
-------------------

- The device, info, protection_domain, snapshot, storagepool and volume modules are supported only on PowerFlex Gen1. They are replaced by v2 modules on PowerFlex Gen2.
- The fault_set, replication_consistency_group, replication_pair, resource_group and sds modules are not supported on PowerFlex Gen2.

New Modules
-----------

- dellemc.powerflex.device_v2 - Manage device on Dell PowerFlex Gen2
- dellemc.powerflex.info_v2 - Gathering information about Dell PowerFlex Gen2
- dellemc.powerflex.protection_domain_v2 - Manage Protection Domain on Dell PowerFlex Gen2
- dellemc.powerflex.snapshot_v2 - Manage Snapshots on Dell PowerFlex Gen2
- dellemc.powerflex.storagepool_v2 - Managing Dell PowerFlex storage pool Gen2
- dellemc.powerflex.volume_v2 - Manage volumes on Dell PowerFlex Gen2

v2.6.1
======

Release Summary
---------------

This release brings several bug fixes and minor changes to the PowerFlex Ansible Modules.

Minor Changes
-------------

- Added none check for mdm cluster id in mdm_cluster module.
- Updated minimum SDK version to 2.6.1.

Bugfixes
--------

- snapshot_policy - Renamed snapshotAccessMode and secureSnapshots to snapshot_access_mode and secure_snapshots respectively.

v2.6.0
======

Minor Changes
-------------

- Added Ansible role to support installation and uninstallation of SDT.
- Info module is enhanced to support the listing of SDTs and NVMe hosts.

New Modules
-----------

- dellemc.powerflex.nvme_host - Manage NVMe Hosts on Dell PowerFlex
- dellemc.powerflex.sdt - Manage SDTs on Dell PowerFlex

v2.5.0
======

Minor Changes
-------------

- Added support for PowerFlex Onyx version(4.6.x).
- Fixed the roles to support attaching the MDM cluster to the gateway.
- The storage pool module has been enhanced to support more features.

v2.4.0
======

Minor Changes
-------------

- Added support for executing Ansible PowerFlex modules and roles on AWS environment.

v2.3.0
======

Minor Changes
-------------

- Added support for PowerFlex ansible modules and roles on Azure.
- Added support for resource group provisioning to validate, deploy, edit, add nodes and delete a resource group.
- The Info module is enhanced to list the firmware repositories.

New Modules
-----------

- dellemc.powerflex.resource_group - Manage resource group deployments on Dell PowerFlex

v2.2.0
======

Minor Changes
-------------

- The Info module is enhanced to retrieve lists related to fault sets, service templates, deployments, and managed devices.
- The SDS module has been enhanced to facilitate SDS creation within a fault set.

New Modules
-----------

- dellemc.powerflex.fault_set - Manage Fault Sets on Dell PowerFlex

v2.1.0
======

Minor Changes
-------------

- Added support for PowerFlex Denver version(4.5.x) to TB and Config role.

v2.0.1
======

Minor Changes
-------------

- Added Ansible role to support creation and deletion of protection domain, storage pool and fault set.
- Added Ansible role to support installation and uninstallation of Active MQ.
- Added support for PowerFlex Denver version(4.5.x)
- Added support for SDC installation on ESXi, Rocky Linux and Windows OS.

v1.9.0
======

Minor Changes
-------------

- Added Ansible role to support installation and uninstallation of Gateway.
- Added Ansible role to support installation and uninstallation of SDR.
- Added Ansible role to support installation and uninstallation of Web UI.

v1.8.0
======

Minor Changes
-------------

- Added Ansible role to support installation and uninstallation of LIA.
- Added Ansible role to support installation and uninstallation of MDM.
- Added Ansible role to support installation and uninstallation of SDS.
- Added Ansible role to support installation and uninstallation of TB.

v1.7.0
======

Minor Changes
-------------

- Added Ansible role to support installation and uninstallation of SDC.
- Added sample playbooks for the modules.
- Device module is enhanced to support force addition of device to the SDS.
- Info module is enhanced to list statistics in snapshot policies.
- Replication consistency group module is enhanced to support failover, restore, reverse, switchover, and sync operations.
- SDC module is enhanced to configure performance profile and to remove SDC.
- Updated modules to adhere with ansible community guidelines.

New Modules
-----------

- dellemc.powerflex.snapshot_policy - Manage snapshot policies on Dell PowerFlex

v1.6.0
======

Minor Changes
-------------

- Info module is enhanced to support the listing of replication pairs.

New Modules
-----------

- dellemc.powerflex.replication_pair - Manage replication pairs on Dell PowerFlex

v1.5.0
======

Minor Changes
-------------

- Info module is enhanced to support the listing replication consistency groups.
- Renamed gateway_host to hostname
- Renamed verifycert to validate_certs.
- Updated modules to adhere with ansible community guidelines.

New Modules
-----------

- dellemc.powerflex.replication_consistency_group - Manage replication consistency groups on Dell PowerFlex

v1.4.0
======

Minor Changes
-------------

- Added support for 4.0.x release of PowerFlex OS.
- Info module is enhanced to support the listing volumes and storage pools with statistics data.
- Storage pool module is enhanced to get the details with statistics data.
- Volume module is enhanced to get the details with statistics data.

v1.3.0
======

Minor Changes
-------------

- Added execution environment manifest file to support building an execution environment with ansible-builder.
- Enabled the check_mode support for info module

New Modules
-----------

- dellemc.powerflex.mdm_cluster - Manage MDM cluster on Dell PowerFlex

v1.2.0
======

Minor Changes
-------------

- Names of previously released modules have been changed from ``dellemc_powerflex_<module name>`` to ``<module name>``.

New Modules
-----------

- dellemc.powerflex.protection_domain - Manage Protection Domain on Dell PowerFlex

v1.1.1
======

Deprecated Features
-------------------

- The dellemc_powerflex_gatherfacts module is deprecated and replaced with dellemc_powerflex_info

v1.1.0
======

Minor Changes
-------------

- Added dual licensing.
- Gatherfacts module is enhanced to list devices.

New Modules
-----------

- dellemc.powerflex.device - Manage device on Dell PowerFlex
- dellemc.powerflex.sds - Manage SDS on Dell PowerFlex

v1.0.0
======

New Modules
-----------

- dellemc.powerflex.info - Gathering information about Dell PowerFlex
- dellemc.powerflex.sdc - Manage SDCs on Dell PowerFlex
- dellemc.powerflex.snapshot - Manage Snapshots on Dell PowerFlex
- dellemc.powerflex.storagepool - Managing Dell PowerFlex storage pool
- dellemc.powerflex.volume - Manage volumes on Dell PowerFlex
