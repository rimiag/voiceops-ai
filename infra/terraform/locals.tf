# VoiceOps AI - Terraform Locals

locals {
  common_tags = {
    Project     = "VoiceOps"
    Environment = var.environment
    ManagedBy   = "Terraform"
  }
}
