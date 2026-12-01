# Ansible Test Results

## Test Environment

- Date: 1 December 2026
- Ansible Core: 2.19.15
- Ansible Lint: 26.11.1
- Target: Oracle Cloud K3s VM
- Inventory group: `oracle_k3s`

## 1. Playbook Syntax

Command:

```bash
ansible-playbook playbooks/site.yml --syntax-check
```

Result: Passed. The playbook syntax was valid.

## 2. Ansible Lint

Command:

```bash
ansible-lint playbooks/site.yml
```

Result:

`Passed: 0 failure(s), 0 warning(s) in 6 files processed of 6 encountered.`

## 3. Check Mode

Command:

```bash
ansible-playbook playbooks/site.yml --check --diff
```

Result: Passed.

Execution summary:

`ok=17 changed=0 unreachable=0 failed=0 skipped=0 rescued=0 ignored=0`

## 4. Live Execution and Idempotency

Command:

```bash
ansible-playbook playbooks/site.yml
```

The first live execution passed with no changes.

The playbook was then executed a second time. It also passed with:

`ok=17 changed=0 unreachable=0 failed=0 skipped=0 rescued=0 ignored=0`

Result: Idempotency check passed. The second execution reported zero changes.

## 5. SSH Connectivity

Command:

```bash
ansible oracle_k3s -m ansible.builtin.ping
```

Result: Passed. The Oracle host returned `pong`.

## 6. Independent Kubernetes Validation

The local Kubernetes context was `docker-desktop`, so the Oracle cluster was checked remotely through Ansible rather than using the local `kubectl` context.

Commands executed from the repository's `ansible/` directory:

```bash
ansible oracle_k3s -b -m command -a "/usr/local/bin/k3s kubectl get nodes"

ansible oracle_k3s -b -m command -a "/usr/local/bin/k3s kubectl get pods -A"

ansible oracle_k3s -b -m command -a "/usr/local/bin/k3s kubectl get services -A"
```

Results:

- Oracle node `weather-platform-vcn` reported `Ready`.
- Airflow API server and DAG processor were running.
- Airflow scheduler was running, with one previous restart.
- FastAPI and Prediction Dashboard were running.
- MLflow tracking server was running.
- PostgreSQL and MinIO were running.
- Traefik and core Kubernetes services were running.
- Airflow initialisation and MLflow migration-check pods had completed successfully.

The Kubernetes service listing confirmed the expected platform services and their configured ports.

The Ansible command module may report read-only `kubectl get` commands as `CHANGED`. This reflects command-module reporting; these inspection commands did not modify Kubernetes resources.

## 7. CI Validation

The Ansible validation job was added to `.github/workflows/ci.yml`.

Local checks passed using the tracked example inventory:

```bash
ansible-playbook -i inventory/hosts.example.yml playbooks/site.yml --syntax-check
ansible-lint playbooks/site.yml
```

`git diff --check` also passed.

Remote GitHub Actions execution has not yet been confirmed.

## Overall Test Status

Ansible syntax, lint, check mode, live execution, idempotency, SSH connectivity and independent Kubernetes health checks passed on 1 December 2026.

