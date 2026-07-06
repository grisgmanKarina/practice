import React, { useState } from 'react';

function App() {
  const [status, setStatus] = useState('');
  const [filename, setFilename] = useState('');
  const [query, setQuery] = useState('');
  const [genStatus, setGenStatus] = useState('');
  const [docType, setDocType] = useState('');
  const [aiPreview, setAiPreview] = useState('');

  const handleCreateDoc = async () => {
    setStatus('Создание документа...');
    try {
      const response = await fetch('http://localhost:5000/api/create_test_doc', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      });
      const data = await response.json();
      if (data.status === 'ok') {
        setStatus('Документ создан!');
        setFilename(data.filename);
      } else {
        setStatus('Ошибка: ' + data.message);
      }
    } catch (error) {
      setStatus('Ошибка сети: ' + error.message);
    }
  };

  const handleGenerate = async () => {
    if (!query.trim()) {
      setGenStatus('Введите запрос');
      return;
    }
    setGenStatus('Генерация...');
    setDocType('');
    setAiPreview('');
    try {
      const response = await fetch('http://localhost:5000/api/generate_doc', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query })
      });
      const data = await response.json();
      if (data.status === 'ok') {
        setGenStatus('Документ создан: ' + data.filename);
        setDocType('Тип: ' + data.type);
        if (data.ai_text_preview) {
          setAiPreview('Превью текста: ' + data.ai_text_preview);
        }
      } else {
        setGenStatus('Ошибка: ' + data.message);
      }
    } catch (error) {
      setGenStatus('Ошибка сети: ' + error.message);
    }
  };

  return (
    <div style={{ padding: '20px', fontFamily: 'Arial', maxWidth: '600px', margin: '0 auto' }}>
      <h1>AI Агент для документов</h1>
      
      <hr />
      <h3>Тестовое создание</h3>
      <button onClick={handleCreateDoc} style={{ padding: '10px 20px', fontSize: '16px' }}>
        Создать тестовый документ
      </button>
      {status && <p><strong>Статус:</strong> {status}</p>}
      {filename && <p><strong>Файл:</strong> {filename}</p>}

      <hr />
      <h3>Генерация по запросу</h3>
      <div>
        <input 
          type="text" 
          value={query} 
          onChange={(e) => setQuery(e.target.value)} 
          placeholder="Например: докладная на командировку в Москву..."
          style={{ padding: '8px', width: '70%', marginRight: '10px' }}
        />
        <button onClick={handleGenerate} style={{ padding: '10px 20px' }}>
          Сгенерировать
        </button>
      </div>
      {genStatus && <p><strong>Результат:</strong> {genStatus}</p>}
      {docType && <p><strong>{docType}</strong></p>}
      {aiPreview && <p><strong>{aiPreview}</strong></p>}
    </div>
  );
}

export default App;