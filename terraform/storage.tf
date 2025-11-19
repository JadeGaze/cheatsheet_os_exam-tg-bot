# Bucket для хранения промптов
resource "yandex_storage_bucket" "prompts_bucket" {
  bucket     = var.bucket_name
  access_key = yandex_iam_service_account_static_access_key.sa_static_key.access_key
  secret_key = yandex_iam_service_account_static_access_key.sa_static_key.secret_key

  # Публичный доступ на чтение (для упрощения доступа из функции)
  grant {
    type        = "Group"
    permissions = ["READ"]
    uri         = "http://acs.amazonaws.com/groups/global/AllUsers"
  }
}

# Загрузка промпта для классификации
resource "yandex_storage_object" "classification_prompt" {
  bucket     = yandex_storage_bucket.prompts_bucket.bucket
  key        = "classification_prompt.txt"
  source     = "../prompts/classification_prompt.txt"
  access_key = yandex_iam_service_account_static_access_key.sa_static_key.access_key
  secret_key = yandex_iam_service_account_static_access_key.sa_static_key.secret_key

  # Публичный доступ на чтение
  acl = "public-read"
}

# Загрузка промпта для генерации ответов
resource "yandex_storage_object" "answer_prompt" {
  bucket     = yandex_storage_bucket.prompts_bucket.bucket
  key        = "answer_prompt.txt"
  source     = "../prompts/answer_prompt.txt"
  access_key = yandex_iam_service_account_static_access_key.sa_static_key.access_key
  secret_key = yandex_iam_service_account_static_access_key.sa_static_key.secret_key

  # Публичный доступ на чтение
  acl = "public-read"
}

