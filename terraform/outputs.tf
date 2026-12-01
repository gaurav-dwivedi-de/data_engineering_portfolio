output "oracle_vm_public_ip" {
  description = "Public IPv4 address of the Weather Intelligence Platform Oracle K3s VM"
  value       = oci_core_instance.weather_platform_k3s.public_ip
}
