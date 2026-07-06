from flask import Flask, request, jsonify
from flask_cors import CORS
import os
from datetime import datetime
from docx import Document

app = Flask(__name__)
CORS(app)

# Папки
DOCS_FOLDER = os.path.join(os.path.dirname(__file__), 'documents')
TEMPLATES_FOLDER = os.path.join(os.path.dirname(__file__), 'templates')

# Создаём папки, если их нет
os.makedirs(DOCS_FOLDER, exist_ok=True)
os.makedirs(TEMPLATES_FOLDER, exist_ok=True)

# Создаём шаблон, если его нет
template_path = os.path.join(TEMPLATES_FOLDER, 'template.docx')
if not os.path.exists(template_path):
    doc = Document()
    doc.add_heading('Шаблон документа', level=1)
    doc.add_paragraph('Здесь будет содержание, сгенерированное на основе запроса.')
    doc.save(template_path)
    print("Создан шаблон template.docx")

@app.route('/')
def hello():
    return "Привет! Бэкенд работает!"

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

# --- НОВЫЙ ЭНДПОИНТ: генерация по запросу ---
@app.route('/api/generate_doc', methods=['POST'])
def generate_doc():
    data = request.get_json()
    query = data.get('query', '')
    if not query:
        return jsonify({'status': 'error', 'message': 'Query is empty'}), 400

    try:
        # Открываем шаблон
        doc = Document(template_path)
        # Добавляем запрос как новый параграф
        doc.add_paragraph(f'Запрос пользователя: {query}')
        doc.add_paragraph(f'Сгенерировано: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
        
        filename = f"doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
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

if __name__ == '__main__':
    app.run(debug=True, port=5000)