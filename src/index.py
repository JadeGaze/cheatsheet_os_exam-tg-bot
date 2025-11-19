import json
import os
import base64
import requests
from typing import Dict, Any, Optional, List

# Константы для сообщений
HELP_MESSAGE = """Я помогу ответить на экзаменационный вопрос по «Операционным системам».
Присылайте вопрос — фото или текстом."""

NOT_QUESTION_MESSAGE = """Я не могу понять вопрос.
Пришлите экзаменационный вопрос по «Операционным системам» — фото или текстом."""

ANSWER_GENERATION_ERROR = "Я не смог подготовить ответ на экзаменационный вопрос."

MULTIPLE_PHOTOS_ERROR = "Я могу обработать только одну фотографию."

PHOTO_PROCESSING_ERROR = "Я не могу обработать эту фотографию."

OTHER_MESSAGE_ERROR = "Я могу обработать только текстовое сообщение или фотографию."

processed_media_groups = {}


def handler(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Основная функция-обработчик для Yandex Cloud Function.
    Обрабатывает webhook от Telegram.
    """
    try:
        body = json.loads(event.get('body', '{}'))

        if 'message' not in body:
            return {
                'statusCode': 200,
                'body': json.dumps({'ok': True})
            }

        message = body['message']
        chat_id = message['chat']['id']

        if 'media_group_id' in message:
            media_group_id = message['media_group_id']

            if media_group_id in processed_media_groups:
                return {'statusCode': 200, 'body': json.dumps({'ok': True})}

            processed_media_groups[media_group_id] = True
            send_message(chat_id, MULTIPLE_PHOTOS_ERROR)
            return {'statusCode': 200, 'body': json.dumps({'ok': True})}

        if 'text' in message and message['text'].startswith('/'):
            command = message['text'].split()[0]
            if command in ['/start', '/help']:
                send_message(chat_id, HELP_MESSAGE)
                return {'statusCode': 200, 'body': json.dumps({'ok': True})}

        if 'text' in message:
            handle_text_message(chat_id, message['text'])

        elif 'photo' in message:
            handle_photo_message(chat_id, message['photo'])

        else:
            send_message(chat_id, OTHER_MESSAGE_ERROR)

        return {
            'statusCode': 200,
            'body': json.dumps({'ok': True})
        }

    except Exception as e:
        print(f"Error in handler: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


def handle_text_message(chat_id: int, text: str) -> None:
    """
    Обработка текстового сообщения.
    """
    is_question = classify_message(text)

    if not is_question:
        send_message(chat_id, NOT_QUESTION_MESSAGE)
        return

    answer = generate_answer(text)

    if answer:
        send_message(chat_id, answer)
    else:
        send_message(chat_id, ANSWER_GENERATION_ERROR)


def handle_photo_message(chat_id: int, photos: List[Dict[str, Any]]) -> None:
    """
    Обработка фотографии.
    """
    if len(photos) > 1:
        pass

    photo = photos[-1]
    file_id = photo['file_id']

    image_data = download_photo(file_id)

    if not image_data:
        send_message(chat_id, PHOTO_PROCESSING_ERROR)
        return

    recognized_text = recognize_text_from_image(image_data)

    if not recognized_text:
        send_message(chat_id, PHOTO_PROCESSING_ERROR)
        return

    handle_text_message(chat_id, recognized_text)


def download_photo(file_id: str) -> Optional[bytes]:
    """
    Скачивание фотографии через Telegram Bot API.
    """
    try:
        token = os.environ.get('TELEGRAM_TOKEN')

        get_file_url = f"https://api.telegram.org/bot{token}/getFile"
        response = requests.get(get_file_url, params={'file_id': file_id})

        if response.status_code != 200:
            print(f"Error getting file info: {response.text}")
            return None

        file_path = response.json()['result']['file_path']

        download_url = f"https://api.telegram.org/file/bot{token}/{file_path}"
        file_response = requests.get(download_url)

        if file_response.status_code != 200:
            print(f"Error downloading file: {file_response.text}")
            return None

        return file_response.content

    except Exception as e:
        print(f"Error in download_photo: {e}")
        return None


def get_image_mime_type(image_data: bytes) -> str:
    """
    Определение MIME-type изображения по magic numbers.
    """
    if len(image_data) < 4:
        return "image/jpeg"  # По умолчанию

    if image_data[0:3] == b'\xFF\xD8\xFF':
        return "image/jpeg"

    if image_data[0:4] == b'\x89PNG':
        return "image/png"

    return "image/jpeg"


def recognize_text_from_image(image_data: bytes) -> Optional[str]:
    """
    Распознавание текста с изображения через Yandex Vision OCR.
    """
    try:
        folder_id = os.environ.get('FOLDER_ID')
        iam_token = get_iam_token()

        if not iam_token:
            print("Failed to get IAM token")
            return None

        if len(image_data) > 20 * 1024 * 1024:
            print("Image size exceeds 20 MB limit")
            return None

        mime_type = get_image_mime_type(image_data)

        image_base64 = base64.b64encode(image_data).decode('utf-8')

        ocr_url = "https://ocr.api.cloud.yandex.net/ocr/v1/recognizeText"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {iam_token}",
            "x-folder-id": folder_id
        }

        body = {
            "mimeType": mime_type,
            "languageCodes": ["ru", "en"],
            "model": "page",
            "content": image_base64
        }

        response = requests.post(ocr_url, headers=headers, json=body)

        if response.status_code != 200:
            print(f"OCR API error: {response.text}")
            return None

        result = response.json()

        if 'result' in result and 'textAnnotation' in result['result']:
            text_annotation = result['result']['textAnnotation']

            if 'fullText' in text_annotation:
                return text_annotation['fullText'].strip()

            if 'blocks' in text_annotation:
                recognized_text = ""
                for block in text_annotation['blocks']:
                    if 'lines' in block:
                        for line in block['lines']:
                            if 'words' in line:
                                for word in line['words']:
                                    if 'text' in word:
                                        recognized_text += word['text'] + " "
                                recognized_text += "\n"
                return recognized_text.strip()

        return None

    except Exception as e:
        print(f"Error in recognize_text_from_image: {e}")
        return None


def classify_message(text: str) -> bool:
    """
    Классификация сообщения через YandexGPT API.
    Возвращает True, если текст является экзаменационным вопросом.
    """
    try:
        classification_prompt = get_prompt_from_storage('classification_prompt.txt')

        if not classification_prompt:
            print("Failed to get classification prompt")
            return False

        full_prompt = f"{classification_prompt}\n\nТекст для анализа: {text}"

        response_text = call_yandex_gpt(full_prompt)

        if not response_text:
            return False

        response_upper = response_text.upper().strip()
        return 'ДА' in response_upper or 'YES' in response_upper

    except Exception as e:
        print(f"Error in classify_message: {e}")
        return False


def generate_answer(question: str) -> Optional[str]:
    """
    Генерация ответа на экзаменационный вопрос через YandexGPT API.
    """
    try:
        answer_prompt = get_prompt_from_storage('answer_prompt.txt')

        if not answer_prompt:
            print("Failed to get answer prompt")
            return None

        full_prompt = f"{answer_prompt}\n\nВОПРОС СТУДЕНТА: {question}\n\nТвой ответ:"

        response_text = call_yandex_gpt(full_prompt, max_tokens=2000)

        return response_text

    except Exception as e:
        print(f"Error in generate_answer: {e}")
        return None


def call_yandex_gpt(prompt: str, max_tokens: int = 500) -> Optional[str]:
    """
    Вызов YandexGPT API для генерации текста.
    """
    try:
        folder_id = os.environ.get('FOLDER_ID')
        iam_token = get_iam_token()

        if not iam_token:
            print("Failed to get IAM token")
            return None

        url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {iam_token}"
        }

        body = {
            "modelUri": f"gpt://{folder_id}/yandexgpt-lite",
            "completionOptions": {
                "stream": False,
                "temperature": 0.6,
                "maxTokens": str(max_tokens)
            },
            "messages": [
                {
                    "role": "user",
                    "text": prompt
                }
            ]
        }

        response = requests.post(url, headers=headers, json=body)

        if response.status_code != 200:
            print(f"YandexGPT API error: {response.text}")
            return None

        result = response.json()

        if 'result' in result and 'alternatives' in result['result']:
            alternatives = result['result']['alternatives']
            if len(alternatives) > 0:
                return alternatives[0]['message']['text']

        return None

    except Exception as e:
        print(f"Error in call_yandex_gpt: {e}")
        return None


def get_iam_token() -> Optional[str]:
    """
    Получение IAM токена для сервисного аккаунта через метаданные.
    """
    try:
        url = "http://169.254.169.254/computeMetadata/v1/instance/service-accounts/default/token"
        headers = {"Metadata-Flavor": "Google"}

        response = requests.get(url, headers=headers)

        if response.status_code == 200:
            return response.json()['access_token']
        else:
            print(f"Failed to get IAM token: {response.text}")
            return None

    except Exception as e:
        print(f"Error getting IAM token: {e}")
        return None


def get_prompt_from_storage(key: str) -> Optional[str]:
    """
    Получение промпта из Yandex Object Storage.
    """
    try:
        bucket_name = os.environ.get('BUCKET_NAME')
        aws_access_key_id = os.environ.get('AWS_ACCESS_KEY_ID')
        aws_secret_access_key = os.environ.get('AWS_SECRET_ACCESS_KEY')

        url = f"https://storage.yandexcloud.net/{bucket_name}/{key}"

        response = requests.get(url)

        if response.status_code == 200:
            return response.text
        else:
            print(f"Failed to get prompt from storage: {response.status_code}")
            return None

    except Exception as e:
        print(f"Error in get_prompt_from_storage: {e}")
        return None


def send_message(chat_id: int, text: str) -> bool:
    """
    Отправка сообщения пользователю через Telegram Bot API.
    """
    try:
        token = os.environ.get('TELEGRAM_TOKEN')
        url = f"https://api.telegram.org/bot{token}/sendMessage"

        data = {
            'chat_id': chat_id,
            'text': text
        }

        response = requests.post(url, json=data)

        if response.status_code != 200:
            print(f"Error sending message: {response.text}")
            return False

        return True

    except Exception as e:
        print(f"Error in send_message: {e}")
        return False
