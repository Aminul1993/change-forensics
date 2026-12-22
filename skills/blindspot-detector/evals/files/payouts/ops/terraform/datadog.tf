# Datadog monitors for the payouts service live in the platform team's shared module.

module "payouts_monitors" {
  source  = "git::https://git.example.internal/platform/datadog-monitors.git//services/payouts?ref=v3.2.0"
  service = "payouts"
}
