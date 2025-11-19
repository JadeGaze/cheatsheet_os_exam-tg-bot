# API Gateway для Telegram Webhook
resource "yandex_api_gateway" "bot_gateway" {
  name        = "os-exam-bot-gateway"
  description = "API Gateway for Telegram Bot Webhook"

  spec = <<-EOT
    openapi: 3.0.0
    info:
      title: OS Exam Bot API
      version: 1.0.0
    paths:
      /{webhook_path}:
        post:
          x-yc-apigateway-integration:
            type: cloud_functions
            function_id: ${yandex_function.bot_function.id}
            service_account_id: ${yandex_iam_service_account.bot_sa.id}
          operationId: webhook
          parameters:
            - name: webhook_path
              in: path
              required: true
              schema:
                type: string
          responses:
            '200':
              description: OK
  EOT

  depends_on = [
    yandex_function.bot_function
  ]
}

