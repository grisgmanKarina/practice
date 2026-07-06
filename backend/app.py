from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import json
from datetime import datetime
from docx import Document
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

app = Flask(__name__)
CORS(app)

DOCS_FOLDER = os.path.join(os.path.dirname(__file__), 'documents')
TEMPLATES_FOLDER = os.path.join(os.path.dirname(__file__), 'templates')
METADATA_FILE = os.path.join(os.path.dirname(__file__), 'metadata.json')

os.makedirs(DOCS_FOLDER, exist_ok=True)
os.makedirs(TEMPLATES_FOLDER, exist_ok=True)

def load_metadata():
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_metadata(metadata):
    with open(METADATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

def create_template(name, heading, content):
    path = os.path.join(TEMPLATES_FOLDER, name)
    if not os.path.exists(path):
        doc = Document()
        doc.add_heading(heading, level=1)
        doc.add_paragraph(content)
        doc.save(path)
        print(f"Создан шаблон: {name}")

create_template('template_general.docx', 'Общий документ', 'Содержание будет сгенерировано ИИ.')
create_template('template_report.docx', 'Докладная записка', 'Текст докладной будет сгенерирован ИИ.')
create_template('template_order.docx', 'Приказ', 'Текст приказа будет сгенерирован ИИ.')
create_template('template_letter.docx', 'Письмо', 'Текст письма будет сгенерирован ИИ.')

def detect_doc_type(query):
    q = query.lower()
    if 'докладн' in q:
        return 'report'
    elif 'приказ' in q:
        return 'order'
    elif 'письм' in q:
        return 'letter'
    else:
        return 'general'

def generate_text_from_openai(prompt):
    api_key = os.getenv('CHATANYWHERE_API_KEY')
    if not api_key:
        return "Ошибка: не найден CHATANYWHERE_API_KEY в .env файле"

    try:
        client = OpenAI(
            api_key=api_key,
            base_url="https://api.chatanywhere.tech/v1"
        )
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты помощник по созданию деловых документов. Генерируй только текст документа, без лишних пояснений."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Ошибка при обращении к ChatAnywhere: {str(e)}"

@app.route('/')
def hello():
    return "Привет! Бэкенд работает."

@app.route('/api/create_test_doc', methods=['POST'])
def create_test_doc():
    try:
        doc = Document()
        doc.add_heading('Тестовый документ', level=1)
        doc.add_paragraph('Это тестовый документ, созданный из Flask-сервера.')
        doc.add_paragraph(f'Создан: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        filename = f"test_doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        filepath = os.path.join(DOCS_FOLDER, filename)
        doc.save(filepath)
        return jsonify({
            'status': 'ok',
            'message': 'Документ создан',
            'filename': filename,
            'path': filepath
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/generate_doc', methods=['POST'])
def generate_doc():
    data = request.get_json()
    query = data.get('query', '')
    if not query:
        return jsonify({'status': 'error', 'message': 'Query is empty'}), 400

    try:
        doc_type = detect_doc_type(query)
        template_map = {
            'report': 'template_report.docx',
            'order': 'template_order.docx',
            'letter': 'template_letter.docx',
            'general': 'template_general.docx'
        }
        template_name = template_map.get(doc_type, 'template_general.docx')
        template_path = os.path.join(TEMPLATES_FOLDER, template_name)

        prompt = f"Создай официальный документ на основе запроса: {query}. Напиши только текст документа."
        ai_text = generate_text_from_openai(prompt)

        doc = Document(template_path)
        doc.add_paragraph(ai_text)
        doc.add_paragraph(f'\n---\nЗапрос пользователя: {query}')
        doc.add_paragraph(f'Сгенерировано через ChatAnywhere: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        
        filename = f"{doc_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        filepath = os.path.join(DOCS_FOLDER, filename)
        doc.save(filepath)

        metadata = load_metadata()
        metadata.append({
            'filename': filename,
            'query': query,
            'type': doc_type,
            'created_at': datetime.now().isoformat()
        })
        save_metadata(metadata)

        preview = ai_text[:200] + '...' if len(ai_text) > 200 else ai_text
        return jsonify({
            'status': 'ok',
            'message': 'Документ создан с использованием ChatAnywhere',
            'filename': filename,
            'path': filepath,
            'type': doc_type,
            'ai_text_preview': preview
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)