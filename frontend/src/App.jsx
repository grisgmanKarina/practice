import React, { useState, useEffect, useRef } from 'react';
import {
  Container, TextField, Button, Typography, Box, Paper, Alert, CircularProgress,
  List, ListItem, ListItemText, Chip, Divider, Dialog, DialogTitle,
  DialogContent, DialogActions, Grid
} from '@mui/material';
import SendIcon from '@mui/icons-material/Send';
import DescriptionIcon from '@mui/icons-material/Description';
import RestartAltIcon from '@mui/icons-material/RestartAlt';
import EditIcon from '@mui/icons-material/Edit';

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [sessionId] = useState(() => Math.random().toString(36).substr(2, 9));
  const [finished, setFinished] = useState(false);
  const [editData, setEditData] = useState(null);
  const [editOpen, setEditOpen] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    setMessages([{
      id: Date.now(),
      text: 'Привет! Я AI-агент для создания документов. Напиши, какой документ тебе нужен (например, "докладная на командировку")',
      sender: 'bot',
      type: 'message'
    }]);
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const sendMessage = async (text, extraData = null) => {
    if (!text.trim() && !extraData) return;

    const userMsg = {
      id: Date.now(),
      text: text || 'Обновление данных',
      sender: 'user',
      type: 'message'
    };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);
    setError('');

    try {
      const payload = { message: text, session_id: sessionId };
      if (extraData) {
        payload.update_data = extraData;
      }
      const response = await fetch('http://localhost:5000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await response.json();

      setLoading(false);

      if (data.type === 'error') {
        setError(data.response);
        return;
      }

      const botMsg = {
        id: Date.now() + 1,
        text: data.response,
        sender: 'bot',
        type: data.type,
        options: data.options || [],
        finished: data.finished || false,
        filename: data.filename || null,
        preview: data.preview || null,
        data: data.data || null,
        edit_mode: data.edit_mode || false
      };

      setMessages(prev => [...prev, botMsg]);

      if (data.finished) {
        setFinished(true);
      }
      if (data.edit_mode && data.data) {
        setEditData(data.data);
      }
    } catch (err) {
      setLoading(false);
      setError('Ошибка сети: ' + err.message);
    }
  };

  const handleOptionClick = (option) => {
    sendMessage(option);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !loading) {
      sendMessage(input);
    }
  };

  const handleReset = async () => {
    setMessages([]);
    setFinished(false);
    setError('');
    setEditData(null);
    setEditOpen(false);
    try {
      await fetch('http://localhost:5000/api/reset_chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId })
      });
    } catch (e) {
      console.error('Reset error:', e);
    }
    setMessages([{
      id: Date.now(),
      text: 'Привет! Я AI-агент для создания документов. Напиши, какой документ тебе нужен (например, "докладная на командировку")',
      sender: 'bot',
      type: 'message'
    }]);
  };

  const openEditDialog = (data) => {
    setEditData(data);
    setEditOpen(true);
  };

  const closeEditDialog = () => {
    setEditOpen(false);
  };

  const handleEditSubmit = (updatedData) => {
    // Отправляем обновлённые данные на сервер
    sendMessage('Обновление документа', updatedData);
    setEditOpen(false);
  };

  const renderMessage = (msg) => {
    if (msg.sender === 'user') {
      return (
        <ListItem key={msg.id} sx={{ justifyContent: 'flex-end' }}>
          <Paper sx={{ p: 2, maxWidth: '70%', bgcolor: '#f1f8f9' }}>
            <ListItemText primary={msg.text} />
          </Paper>
        </ListItem>
      );
    } else {
      return (
        <ListItem key={msg.id} sx={{ justifyContent: 'flex-start' }}>
          <Paper sx={{ p: 2, maxWidth: '70%', bgcolor: '#a8d9f8' }}>
            <ListItemText primary={msg.text} />
            {msg.options && msg.options.length > 0 && (
              <Box sx={{ mt: 2, display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                {msg.options.map((opt, idx) => (
                  <Chip
                    key={idx}
                    label={opt}
                    onClick={() => handleOptionClick(opt)}
                    color="primary"
                    variant="outlined"
                    clickable
                  />
                ))}
              </Box>
            )}
            {msg.edit_mode && msg.data && (
              <Box sx={{ mt: 2 }}>
                <Button
                  variant="outlined"
                  startIcon={<EditIcon />}
                  onClick={() => openEditDialog(msg.data)}
                >
                  Редактировать
                </Button>
              </Box>
            )}
            {msg.filename && (
              <Box sx={{ mt: 2 }}>
                <Chip
                  icon={<DescriptionIcon />}
                  label={`Файл: ${msg.filename}`}
                  color="success"
                />
                {msg.preview && (
                  <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                    {msg.preview}
                  </Typography>
                )}
              </Box>
            )}
          </Paper>
        </ListItem>
      );
    }
  };

  return (
    <Container maxWidth="md" sx={{ py: 4 }}>
      <Paper elevation={3} sx={{ p: 4, borderRadius: 3 }}>
        <Box display="flex" alignItems="center" justifyContent="space-between" mb={3}>
          <Box display="flex" alignItems="center" gap={2}>
            <Typography variant="h4" component="h1">
              AI Агент для документов
            </Typography>
          </Box>
          <Button
            variant="outlined"
            color="secondary"
            startIcon={<RestartAltIcon />}
            onClick={handleReset}
            disabled={loading}
          >
            Новый диалог
          </Button>
        </Box>

        <Typography variant="body2" color="text.secondary" mb={3}>
          Я задам уточняющие вопросы, соберу данные и создам документ.
        </Typography>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
            {error}
          </Alert>
        )}

        <Paper variant="outlined" sx={{ height: 400, overflow: 'auto', p: 2, mb: 2 }}>
          <List>
            {messages.map(msg => renderMessage(msg))}
            {loading && (
              <ListItem sx={{ justifyContent: 'flex-start' }}>
                <Paper sx={{ p: 2, bgcolor: '#c0e1f7' }}>
                  <CircularProgress size={24} />
                  <Typography variant="body2" sx={{ display: 'inline', ml: 1 }}>
                    Думаю...
                  </Typography>
                </Paper>
              </ListItem>
            )}
            <div ref={messagesEndRef} />
          </List>
        </Paper>

        <Box display="flex" gap={2}>
          <TextField
            fullWidth
            label="Введите сообщение..."
            variant="outlined"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            disabled={loading || finished}
            placeholder="Напишите ответ..."
          />
          <Button
            variant="contained"
            onClick={() => sendMessage(input)}
            disabled={loading || finished || !input.trim()}
            endIcon={loading ? <CircularProgress size={20} color="inherit" /> : <SendIcon />}
            sx={{ minWidth: 120 }}
          >
            Отправить
          </Button>
        </Box>

        {finished && (
          <Alert severity="success" sx={{ mt: 2 }}>
            Документ создан! Нажмите "Новый диалог" для создания следующего документа.
          </Alert>
        )}
      </Paper>

      {/* Диалог редактирования */}
      <Dialog open={editOpen} onClose={closeEditDialog} maxWidth="sm" fullWidth>
        <DialogTitle>Редактирование документа</DialogTitle>
        <DialogContent>
          {editData && (
            <Box sx={{ mt: 2 }}>
              {Object.keys(editData).map((key) => (
                <TextField
                  key={key}
                  fullWidth
                  label={key.charAt(0).toUpperCase() + key.slice(1)}
                  defaultValue={editData[key] || ''}
                  margin="normal"
                  onChange={(e) => {
                    setEditData(prev => ({ ...prev, [key]: e.target.value }));
                  }}
                />
              ))}
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={closeEditDialog}>Отмена</Button>
          <Button
            onClick={() => handleEditSubmit(editData)}
            variant="contained"
            color="primary"
          >
            Сохранить изменения
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
}

export default App;