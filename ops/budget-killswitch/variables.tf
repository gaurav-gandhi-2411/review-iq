variable "project_id" {
  description = "GCP project ID"
  type        = string
  default     = "reviewiq-prod-260813"
}

variable "project_number" {
  description = "GCP project number (numeric)"
  type        = string
  default     = "433287338182"
}

variable "region" {
  description = "GCP region for Cloud Function"
  type        = string
  default     = "us-central1"
}

variable "billing_account_id" {
  description = "GCP billing account ID"
  type        = string
  # This is the OLD, closed billing account. The new account id is set at apply time
  # (-var billing_account_id=...); it is deliberately not invented here.
  default     = "01285B-91E4CB-70AD7E"
}

variable "target_project_ids" {
  description = "Projects whose billing the kill-switch detaches on a budget breach"
  type        = list(string)
  default = [
    "reviewiq-prod-260813",
    "dealhunter-prod-260812",
    "stylemaitri-prod-260813",
    "triageiq-prod-260812",
  ]
}

variable "alert_email" {
  description = "Email address for budget alert notifications"
  type        = string
  default     = "gaurav.gandhi1129@gmail.com"
}

variable "budget_amount_inr" {
  description = "Monthly budget cap in INR (billing account currency). ₹2500 ≈ $30 USD. Raised from an original ₹100 (~$1.20) cap, which was sized to catch a runaway loop but in practice was tight enough to fire on ordinary traffic growth -- indistinguishable from the exact outage class this account spent 2026-08-12 recovering from, just automated. ₹2500 is meant to represent genuine runaway spend (a misconfigured job or infinite loop), not normal operation. GCP billing latency is still ~24h, so a real runaway could still accumulate close to this amount before the kill switch fires -- that tradeoff is accepted deliberately in exchange for not false-triggering on legitimate usage."
  type        = number
  default     = 200  # account-wide cap; the description above predates the INR 200 account-wide budget
}

variable "dry_run" {
  description = "If 'true', function logs intent but does NOT disable billing. 'false' = production mode."
  type        = string
  default     = "false"
}
