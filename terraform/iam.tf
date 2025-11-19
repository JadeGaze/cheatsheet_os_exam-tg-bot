# Service Account для Cloud Function
resource "yandex_iam_service_account" "bot_sa" {
  name        = "os-exam-bot-sa"
  description = "Service account for OS Exam Bot"
}

# Роль для работы с YandexGPT
resource "yandex_resourcemanager_folder_iam_member" "sa_ai_language_models_user" {
  folder_id = var.folder_id
  role      = "ai.languageModels.user"
  member    = "serviceAccount:${yandex_iam_service_account.bot_sa.id}"
}

# Роль для работы с Vision OCR
resource "yandex_resourcemanager_folder_iam_member" "sa_ai_vision_user" {
  folder_id = var.folder_id
  role      = "ai.vision.user"
  member    = "serviceAccount:${yandex_iam_service_account.bot_sa.id}"
}

# Роль для чтения из Object Storage
resource "yandex_resourcemanager_folder_iam_member" "sa_storage_viewer" {
  folder_id = var.folder_id
  role      = "storage.admin"
  member    = "serviceAccount:${yandex_iam_service_account.bot_sa.id}"
}

# Роль для выполнения функций
resource "yandex_resourcemanager_folder_iam_member" "sa_functions_invoker" {
  folder_id = var.folder_id
  role      = "functions.functionInvoker"
  member    = "serviceAccount:${yandex_iam_service_account.bot_sa.id}"
}

# Static Access Keys для доступа к Object Storage
resource "yandex_iam_service_account_static_access_key" "sa_static_key" {
  service_account_id = yandex_iam_service_account.bot_sa.id
  description        = "Static access key for Object Storage"
}

