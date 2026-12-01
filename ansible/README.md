# Ansible Configuration Management

## Overview

Ansible manages configuration and validates the Oracle Cloud VM hosting the Weather Intelligence Platform K3s cluster.

It complements the existing infrastructure:
- Terraform provisions cloud infrastructure.
- Ansible configures and validates the Oracle VM.
- K3s runs Kubernetes workloads.
- GitHub Actions handles CI/CD and application deployment.

## Environment

| Component | Version |
|---|---|
| Python | 3.11.15 |
| Ansible Core | 2.19.15 |
| Ansible Lint | 26.11.1 |
| PyYAML | 6.0.3 |
| Oracle OS | Ubuntu 26.04 LTS |
| Architecture | ARM64 |
| K3s | v1.36.5+k3s1 |


## Directory structure

ansible/
├── ansible.cfg
├── README.md
├── inventory/
│   ├── group_vars/
│   │   └── oracle_k3s/
│   │       └── vars.yml
│   └── hosts.example.yml
├── playbooks/
│   ├── configure_host.yml
│   ├── site.yml
│   └── validate_host.yml
├── roles/
│   ├── base_packages/
│   ├── host_configuration/
│   └── k3s_prerequisites/
├── scripts/
│   └── generate_inventory.py
└── tests/
    └── README.md

The real inventory/hosts.yml is maintained locally and gitignored. It must not be committed.

## Roles

### 1. base_packages
- Updates the APT package index.
- Installs curl, ca-certificates, gnupg, git, jq, unzip, python3 and python3-venv.

### 2. host_configuration
- Validates the Ubuntu operating system.
- Confirms ARM64 architecture.
- Reports the remote hostname.

### 3. k3s_prerequisites
- Checks that the K3s systemd service is running.
- Confirms the K3s binary exists and is executable.
- Retrieves the installed K3s version.
- Checks that Kubernetes returns at least one node.
- Verifies every node has a Ready condition.

This role validates the existing K3s installation; it does not install or upgrade K3s.

## Playbooks

| Playbook | Responsibility |
|---|---|
| `configure_host.yml` | Runs base package installation and host configuration |
| `validate_host.yml` | Validates K3s prerequisites |
| `site.yml` | Imports both playbooks in sequence |

The main execution flow is:

1. Configure the Oracle Ubuntu host.
2. Validate the Oracle K3s host.

## Inventory and Terraform Integration

### Inventory

- `inventory/hosts.example.yml` is the tracked example inventory used by CI.
- `inventory/hosts.yml` is the local inventory containing the actual Oracle VM connection details.
- The local inventory is excluded from Git to prevent environment-specific connection details from being committed.

The inventory identifies the `oracle_k3s` group and the `weather-platform-k3s` host.

### Terraform integration

The inventory generator is located at:

`ansible/scripts/generate_inventory.py`

Run it from the repository root:

```bash
python ansible/scripts/generate_inventory.py
```

The script:
1. Runs `terraform output -json` from the Terraform directory.
2. Reads the `oracle_vm_public_ip` output.
3. Validates that the value is a public IPv4 address.
4. Updates the local Ansible inventory.
5. Preserves the existing SSH user, key configuration and Python interpreter.

The generator reads Terraform outputs rather than parsing Terraform state directly. It does not create, modify or destroy cloud infrastructure.

## Running Ansible

Run the following commands from the `ansible/` directory.

### Inspect inventory

```bash
ansible-inventory --list
ansible-inventory --graph
```

### Test SSH connectivity

```bash
ansible oracle_k3s -m ansible.builtin.ping
```

A successful connection returns `pong`.

### Validate playbook syntax

```bash
ansible-playbook playbooks/site.yml --syntax-check
```

### Run Ansible Lint

```bash
ansible-lint playbooks/site.yml
```

### Preview changes

```bash
ansible-playbook playbooks/site.yml --check --diff
```

### Apply configuration and validation

```bash
ansible-playbook playbooks/site.yml
```

Run the playbook again to check idempotency. A second execution with `changed=0` indicates that Ansible has not identified further changes to make.

## GitHub Actions Integration

An Ansible validation job has been added to `.github/workflows/ci.yml`.

The job:
- Uses Python 3.11.
- Installs Ansible Core 2.19.15 and Ansible Lint 26.11.1.
- Runs playbook syntax validation using `inventory/hosts.example.yml`.
- Runs Ansible Lint against `playbooks/site.yml`.

The existing deployment job depends on the Ansible validation job. This prevents deployment from proceeding when the validation job fails.

The Ansible CI job performs syntax and lint validation only. It does not connect to the Oracle VM or execute configuration changes on the production host.

### Local CI validation

The following checks passed locally:

- Playbook syntax validation using the example inventory.
- Ansible Lint: zero failures and zero warnings.
- `git diff --check`.

The workflow has been updated and validated locally. A successful remote GitHub Actions run is still to be confirmed.

## Validation Results — 1 December 2026

The following validation was completed against the Oracle K3s host:

| Validation | Result |
|---|---|
| Playbook syntax | Passed |
| Ansible Lint | Passed — 0 failures, 0 warnings |
| Ansible check mode | Passed |
| First live execution | Passed — changed=0 |
| Second live execution | Passed — changed=0 |
| SSH connectivity | Passed — pong |
| Kubernetes node status | Ready |
| Kubernetes workload checks | Completed |

The second live execution reported:

`ok=17 changed=0 unreachable=0 failed=0 skipped=0 rescued=0 ignored=0`

Independent Kubernetes checks confirmed that the platform workloads were running. Airflow initialisation and the MLflow migration-check pods were completed jobs, as expected.

The GitHub Actions workflow passed local syntax and lint validation. A successful remote workflow run remains to be confirmed.

## Security and Operational Boundaries

- Keep `inventory/hosts.yml` out of Git.
- Never commit SSH private keys, Terraform state files, credentials or Kubernetes Secret values.
- Do not expose private key paths or contents in logs or documentation.
- Use Terraform for infrastructure provisioning and Ansible for host configuration and validation.
- Do not use Ansible to make unplanned changes to the Oracle VM or Kubernetes workloads.
- Review proposed changes before running playbooks against the live host.