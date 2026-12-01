import ipaddress
import json
import subprocess
from pathlib import Path

import yaml


def get_terraform_public_ip(terraform_dir):
    result = subprocess.run(
        ["terraform", "output", "-json"],
        cwd=terraform_dir,
        capture_output=True,
        text=True,
        check=True,
    )

    outputs = json.loads(result.stdout)
    output_name = "oracle_vm_public_ip"

    if output_name not in outputs:
        raise KeyError(f"Terraform output '{output_name}' was not found.")

    output = outputs[output_name]

    if output.get("sensitive", False):
        raise ValueError(f"Terraform output '{output_name}' is sensitive.")

    value = output.get("value")

    if not isinstance(value, str):
        raise ValueError("Terraform public IP output must be a string.")

    try:
        address = ipaddress.ip_address(value)
    except ValueError as exc:
        raise ValueError("Terraform output is not a valid IP address.") from exc

    if address.version != 4 or not address.is_global:
        raise ValueError("Terraform output must be a public IPv4 address.")

    return str(address)


def update_inventory(inventory_path, public_ip):
    with inventory_path.open(encoding="utf-8") as file:
        inventory = yaml.safe_load(file)

    try:
        host_settings = inventory["all"]["children"]["oracle_k3s"]["hosts"][
            "weather-platform-k3s"
        ]
    except (KeyError, TypeError) as exc:
        raise KeyError(
            "Expected inventory host 'weather-platform-k3s' "
            "under all.children.oracle_k3s.hosts."
        ) from exc

    if not isinstance(host_settings, dict):
        raise ValueError("Ansible host configuration must be a YAML mapping.")

    host_settings["ansible_host"] = public_ip

    with inventory_path.open("w", encoding="utf-8") as file:
        yaml.safe_dump(inventory, file, sort_keys=False, default_flow_style=False)

    return host_settings


def main():
    project_root = Path(__file__).resolve().parents[2]
    terraform_dir = project_root / "terraform"
    inventory_path = project_root / "ansible" / "inventory" / "hosts.yml"

    if not inventory_path.is_file():
        raise FileNotFoundError(f"Ansible inventory not found: {inventory_path}")

    public_ip = get_terraform_public_ip(terraform_dir)
    host_settings = update_inventory(inventory_path, public_ip)

    print("Ansible inventory updated successfully.")
    print("Inventory host: weather-platform-k3s")
    print(f"Terraform public IP: {public_ip}")
    print(f"Ansible host address: {host_settings['ansible_host']}")
    print(f"SSH user preserved: {host_settings.get('ansible_user')}")
    print(
        "SSH key configuration preserved: "
        f"{bool(host_settings.get('ansible_ssh_private_key_file'))}"
    )
    print(
        "Python interpreter preserved: "
        f"{host_settings.get('ansible_python_interpreter')}"
    )


if __name__ == "__main__":
    main()
