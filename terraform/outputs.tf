output "api_gateway_domain" {
  description = "API Gateway domain for Telegram Webhook"
  value       = yandex_api_gateway.bot_gateway.domain
}

output "webhook_url" {
  description = "Full webhook URL for Telegram Bot"
  value       = "https://${yandex_api_gateway.bot_gateway.domain}/webhook"
}

output "bucket_name" {
  description = "Name of the Object Storage bucket"
  value       = yandex_storage_bucket.prompts_bucket.bucket
}

output "function_id" {
  description = "ID of the Cloud Function"
  value       = yandex_function.bot_function.id
}

output "service_account_id" {
  description = "ID of the Service Account"
  value       = yandex_iam_service_account.bot_sa.id
}

output "setwebhook_command" {
  description = "Command to set Telegram webhook"
  value       = "curl -X POST https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://${yandex_api_gateway.bot_gateway.domain}/webhook"
}

