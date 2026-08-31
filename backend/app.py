from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)
CORS(app, supports_credentials=True)

DOCS_FOLDER = os.path.join(os.path.dirname(__file__), 'documents')
METADATA_FILE = os.path.join(os.path.dirname(__file__), 'metadata.json')
os.makedirs(DOCS_FOLDER, exist_ok=True)

def load_metadata():
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_metadata(metadata):
    with open(METADATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

def detect_doc_type(query):
    q = query.lower()
    if any(word in q for word in ['докладн', 'командировк', 'отчет', 'служебн', 'командир']):
        return 'report'
    elif 'приказ' in q:
        return 'order'
    elif 'письм' in q:
        return 'letter'
    else:
        return 'general'

def generate_text_from_ai(prompt):
    api_key = os.getenv('CHATANYWHERE_API_KEY')
    if not api_key:
        return "Ошибка: не найден CHATANYWHERE_API_KEY"

    try:
        client = OpenAI(
            api_key=api_key,
            base_url="https://api.chatanywhere.tech/v1"
        )
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты помощник по созданию деловых документов. Генерируй только текст документа, без лишних пояснений. Используй официально-деловой стиль. Обязательно используй все данные, которые тебе передают (Кому, Даты, От и т.д.) и не придумывай свои даты."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Ошибка при обращении к ИИ: {str(e)}"

def generate_doc_text(doc_type, data):
    if doc_type == 'report':
        prompt = f"Составь докладную записку. Кому: {data.get('recipient', 'Не указано')}. Даты командировки: {data.get('dates', 'Не указаны')}. От: {data.get('fullname', 'Не указано')}. Опиши цель командировки и обоснование. В тексте обязательно укажи даты командировки: {data.get('dates', 'Не указаны')}. Не изменяй даты и не придумывай свои, используй только указанные."
    elif doc_type == 'order':
        prompt = f"Составь приказ. Кому: {data.get('recipient', 'Не указано')}. Причина: {data.get('reason', 'Не указана')}. От: {data.get('fullname', 'Не указано')}. Опиши суть приказа."
    elif doc_type == 'letter':
        prompt = f"Составь письмо. Кому: {data.get('recipient', 'Не указано')}. Тема: {data.get('subject', 'Не указана')}. От: {data.get('fullname', 'Не указано')}. Напиши текст письма."
    else:
        prompt = f"Составь документ. Заголовок: {data.get('title', 'Не указан')}. Автор: {data.get('fullname', 'Не указано')}. Опиши содержание документа."
    return generate_text_from_ai(prompt)

def create_docx_via_mcp(filename, content):
    try:
        filepath = os.path.join(DOCS_FOLDER, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return {"status": "ok", "filename": filename, "path": filepath}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# ========== ДИАЛОГОВАЯ ЛОГИКА ==========
conversations = {}

def get_conversation(session_id):
    if session_id not in conversations:
        conversations[session_id] = {
            'step': 'init',
            'doc_type': None,
            'questions': [],
            'current_index': 0,
            'data': {},
            'last_filename': None
        }
    return conversations[session_id]

QUESTIONS_MAP = {
    'report': [
        {'field': 'recipient', 'question': 'Кому адресована докладная?', 'options': ['Руководителю отдела', 'Директору', 'Главному бухгалтеру', 'Другое']},
        {'field': 'dates', 'question': 'Укажите даты командировки:', 'options': ['с 1 по 5 июля', 'с 7 по 12 июля', 'с 15 по 20 июля', 'Другое']},
        {'field': 'fullname', 'question': 'Укажите ваше ФИО:', 'options': ['Иванов И.И.', 'Петров П.П.', 'Сидоров С.С.', 'Другое']}
    ],
    'order': [
        {'field': 'recipient', 'question': 'Кому адресован приказ?', 'options': ['Всем сотрудникам', 'Отделу разработки', 'Бухгалтерии', 'Другое']},
        {'field': 'reason', 'question': 'Укажите причину приказа:', 'options': ['Изменение регламента', 'Новый проект', 'Дисциплинарное взыскание', 'Другое']},
        {'field': 'fullname', 'question': 'Укажите ваше ФИО:', 'options': ['Иванов И.И.', 'Петров П.П.', 'Сидоров С.С.', 'Другое']}
    ],
    'letter': [
        {'field': 'recipient', 'question': 'Кому направлено письмо?', 'options': ['Партнеру', 'Клиенту', 'Госоргану', 'Другое']},
        {'field': 'subject', 'question': 'Укажите тему письма:', 'options': ['Коммерческое предложение', 'Запрос информации', 'Уведомление', 'Другое']},
        {'field': 'fullname', 'question': 'Укажите ваше ФИО:', 'options': ['Иванов И.И.', 'Петров П.П.', 'Сидоров С.С.', 'Другое']}
    ],
    'general': [
        {'field': 'title', 'question': 'Укажите заголовок документа:', 'options': ['Отчет', 'Аналитическая записка', 'Служебная записка', 'Другое']},
        {'field': 'fullname', 'question': 'Укажите ваше ФИО:', 'options': ['Иванов И.И.', 'Петров П.П.', 'Сидоров С.С.', 'Другое']}
    ]
}

def update_data_from_message(data, message):
    msg = message.lower()
    updated = False
    new_data = data.copy()

    # Проверяем ключевые слова для дат (включая "год")
    if 'даты' in msg or 'дата' in msg or 'год' in msg:
        if 'на' in msg:
            parts = msg.split('на', 1)
            if len(parts) > 1:
                new_dates = parts[1].strip()
                if new_dates:
                    new_data['dates'] = new_dates
                    updated = True
        elif 'исправь' in msg:
            parts = msg.split('исправь', 1)
            if len(parts) > 1:
                rest = parts[1].strip()
                if 'на' in rest:
                    parts2 = rest.split('на', 1)
                    if len(parts2) > 1:
                        new_dates = parts2[1].strip()
                        if new_dates:
                            new_data['dates'] = new_dates
                            updated = True

    if 'получател' in msg or 'кому' in msg:
        parts = msg.split('на')
        if len(parts) > 1:
            new_recipient = parts[1].strip()
            if new_recipient:
                new_data['recipient'] = new_recipient
                updated = True

    if 'фио' in msg or 'ф.и.о' in msg or 'имя' in msg:
        parts = msg.split('на')
        if len(parts) > 1:
            new_fullname = parts[1].strip()
            if new_fullname:
                new_data['fullname'] = new_fullname
                updated = True

    if 'тема' in msg or 'причина' in msg:
        if 'на' in msg:
            parts = msg.split('на', 1)
            if len(parts) > 1:
                new_value = parts[1].strip()
                if new_value:
                    if 'тема' in msg:
                        new_data['subject'] = new_value
                    elif 'причина' in msg:
                        new_data['reason'] = new_value
                    updated = True

    if 'заголовок' in msg:
        parts = msg.split('на')
        if len(parts) > 1:
            new_title = parts[1].strip()
            if new_title:
                new_data['title'] = new_title
                updated = True

    return new_data, updated

def generate_final_document(conv, session_id):
    doc_type = conv['doc_type']
    data = conv['data']
    content = generate_doc_text(doc_type, data)

    if conv.get('last_filename'):
        filename = conv['last_filename']
    else:
        filename = f"{doc_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"

    result = create_docx_via_mcp(filename, content)
    if result['status'] != 'ok':
        return {
            'response': f'Ошибка при создании документа: {result["message"]}',
            'type': 'error',
            'finished': False
        }

    metadata = load_metadata()
    if conv.get('last_filename'):
        metadata = [item for item in metadata if item.get('filename') != filename]
    metadata.append({
        'filename': filename,
        'doc_type': doc_type,
        'data': data,
        'created_at': datetime.now().isoformat()
    })
    save_metadata(metadata)

    conv['last_filename'] = filename
    conv['step'] = 'done'
    return {
        'response': f'Документ успешно создан! Файл: {filename}',
        'filename': filename,
        'type': 'done',
        'finished': False,
        'preview': content[:200] + '...' if len(content) > 200 else content,
        'edit_mode': True,
        'data': data
    }

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        user_message = data.get('message', '')
        session_id = data.get('session_id', 'default')

        conv = get_conversation(session_id)
        print(f"[DEBUG] {session_id}: step={conv['step']}, msg={user_message}")

        # === ИНИЦИАЛИЗАЦИЯ ===
        if conv['step'] == 'init':
            doc_type = detect_doc_type(user_message)
            conv['doc_type'] = doc_type
            conv['questions'] = QUESTIONS_MAP.get(doc_type, QUESTIONS_MAP['general'])
            conv['current_index'] = 0
            conv['data'] = {}
            conv['step'] = 'questions'

            if not conv['questions']:
                return jsonify({
                    'response': 'Не удалось определить тип документа. Повторите запрос.',
                    'type': 'error',
                    'finished': False
                })

            first_q = conv['questions'][0]
            return jsonify({
                'response': first_q['question'],
                'options': first_q['options'],
                'type': 'question',
                'finished': False
            })

        # === ОТВЕТЫ НА ВОПРОСЫ ===
        if conv['step'] == 'questions':
            idx = conv['current_index']
            questions = conv['questions']

            if idx >= len(questions):
                result = generate_final_document(conv, session_id)
                return jsonify({
                    'response': result['response'] + '\n\nЕсли хотите что-то изменить, напишите, что именно (например, "исправь дату на 1 сентября 2026"). Или используйте кнопку "Редактировать".',
                    'filename': result.get('filename'),
                    'type': 'done',
                    'finished': False,
                    'preview': result.get('preview'),
                    'edit_mode': True,
                    'data': result.get('data')
                })

            current_q = questions[idx]

            if user_message in current_q['options'] and user_message != 'Другое':
                conv['data'][current_q['field']] = user_message
                conv['current_index'] += 1
                idx = conv['current_index']
                if idx >= len(questions):
                    result = generate_final_document(conv, session_id)
                    return jsonify({
                        'response': result['response'] + '\n\nЕсли хотите что-то изменить, напишите, что именно. Или используйте кнопку "Редактировать".',
                        'filename': result.get('filename'),
                        'type': 'done',
                        'finished': False,
                        'preview': result.get('preview'),
                        'edit_mode': True,
                        'data': result.get('data')
                    })
                next_q = questions[idx]
                return jsonify({
                    'response': next_q['question'],
                    'options': next_q['options'],
                    'type': 'question',
                    'finished': False
                })

            elif user_message == 'Другое':
                return jsonify({
                    'response': f'Введите ваш вариант для "{current_q["question"]}":',
                    'options': [],
                    'type': 'input',
                    'finished': False
                })

            else:
                conv['data'][current_q['field']] = user_message
                conv['current_index'] += 1
                idx = conv['current_index']
                if idx >= len(questions):
                    result = generate_final_document(conv, session_id)
                    return jsonify({
                        'response': result['response'] + '\n\nЕсли хотите что-то изменить, напишите, что именно. Или используйте кнопку "Редактировать".',
                        'filename': result.get('filename'),
                        'type': 'done',
                        'finished': False,
                        'preview': result.get('preview'),
                        'edit_mode': True,
                        'data': result.get('data')
                    })
                next_q = questions[idx]
                return jsonify({
                    'response': next_q['question'],
                    'options': next_q['options'],
                    'type': 'question',
                    'finished': False
                })

        # === РЕДАКТИРОВАНИЕ ПОСЛЕ СОЗДАНИЯ ===
        if conv['step'] == 'done':
            # Если пришёл запрос на обновление данных (из формы)
            if 'update_data' in data:
                new_data = data.get('update_data', {})
                conv['data'].update(new_data)
                result = generate_final_document(conv, session_id)
                return jsonify({
                    'response': result['response'] + '\n\nДокумент обновлён. Если нужно ещё что-то изменить, напишите или используйте кнопку "Редактировать".',
                    'filename': result.get('filename'),
                    'type': 'done',
                    'finished': False,
                    'preview': result.get('preview'),
                    'edit_mode': True,
                    'data': result.get('data')
                })

            # Проверяем текстовую команду на редактирование
            new_data, updated = update_data_from_message(conv['data'], user_message)
            if updated:
                conv['data'] = new_data
                result = generate_final_document(conv, session_id)
                return jsonify({
                    'response': result['response'] + '\n\nДокумент обновлён. Если нужно ещё что-то изменить, напишите или используйте кнопку "Редактировать".',
                    'filename': result.get('filename'),
                    'type': 'done',
                    'finished': False,
                    'preview': result.get('preview'),
                    'edit_mode': True,
                    'data': result.get('data')
                })

            # Завершение диалога
            if user_message.lower() in ['всё верно', 'нет', 'спасибо', 'ок', 'да', 'хорошо', 'завершить']:
                conv['step'] = 'done'
                return jsonify({
                    'response': 'Отлично! Диалог завершён. Нажмите "Новый диалог" для создания нового документа.',
                    'type': 'final',
                    'finished': True
                })

            # Если не поняли, предлагаем кнопку или уточнение
            return jsonify({
                'response': 'Не понял, что вы хотите изменить. Попробуйте написать, например, "исправь дату на 1 сентября 2026" или используйте кнопку "Редактировать". Если хотите завершить, напишите "всё верно".',
                'type': 'error',
                'finished': False
            })

        return jsonify({
            'response': 'Неизвестное состояние. Начните заново.',
            'type': 'error',
            'finished': False
        })

    except Exception as e:
        print(f"[ERROR] /api/chat: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'response': f'Ошибка сервера: {str(e)}',
            'type': 'error',
            'finished': False
        }), 500

@app.route('/api/reset_chat', methods=['POST'])
def reset_chat():
    data = request.get_json()
    session_id = data.get('session_id', 'default')
    if session_id in conversations:
        del conversations[session_id]
    return jsonify({'status': 'ok'})

@app.route('/')
def hello():
    return "Привет! Бэкенд работает."

if __name__ == '__main__':
    app.run(debug=True, port=5000)