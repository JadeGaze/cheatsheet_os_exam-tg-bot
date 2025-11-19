# Архивация кода функции
data "archive_file" "function_zip" {
  type        = "zip"
  output_path = "${path.module}/function.zip"
  
  source {
    content  = file("../src/index.py")
    filename = "index.py"
  }
  
  source {
    content  = file("../requirements.txt")
    filename = "requirements.txt"
  }
}

# Cloud Function
resource "yandex_function" "bot_function" {
  name               = "os-exam-bot-function"
  description        = "Telegram bot for OS exam questions"
  user_hash          = data.archive_file.function_zip.output_base64sha256
  runtime            = "python311"
  entrypoint         = "index.handler"
  memory             = "256"
  execution_timeout  = "30"
  service_account_id = yandex_iam_service_account.bot_sa.id

  environment = {
    TELEGRAM_TOKEN        = var.telegram_token
    FOLDER_ID             = var.folder_id
    BUCKET_NAME           = yandex_storage_bucket.prompts_bucket.bucket
    AWS_ACCESS_KEY_ID     = yandex_iam_service_account_static_access_key.sa_static_key.access_key
    AWS_SECRET_ACCESS_KEY = yandex_iam_service_account_static_access_key.sa_static_key.secret_key
  }

  content {
    zip_filename = data.archive_file.function_zip.output_path
  }

  depends_on = [
    yandex_iam_service_account.bot_sa,
    yandex_resourcemanager_folder_iam_member.sa_ai_language_models_user,
    yandex_resourcemanager_folder_iam_member.sa_ai_vision_user,
    yandex_resourcemanager_folder_iam_member.sa_storage_viewer
  ]
}

# Публичный доступ к функции через API Gateway
resource "yandex_function_iam_binding" "function_public_invoker" {
  function_id = yandex_function.bot_function.id
  role        = "functions.functionInvoker"

  members = [
    "system:allUsers"
  ]
}

