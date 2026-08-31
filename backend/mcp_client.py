import subprocess
import json
import os

def create_docx_via_mcp(filename, content):
    """
    Создаёт документ через Office-Word-MCP-Server.
    """
    try:
        # Запускаем MCP-сервер в режиме инструмента 'create'
        result = subprocess.run(
            [
                "python", "-m", "office_word_mcp_server",
                "create",
                "--filename", filename,
                "--content", content,
                "--output-dir", os.path.join(os.getcwd(), "documents")
            ],
            capture_output=True,
            text=True,
            check=True
        )
        return {"status": "ok", "filename": filename, "path": result.stdout.strip()}
    except subprocess.CalledProcessError as e:
        return {"status": "error", "message": e.stderr}