import secrets
from pathlib import Path

if not Path(".env").exists():
    text = (
        Path(".env.example")
        .read_text()
        .replace("YOUR_PASSWORD", secrets.token_hex(16))
        .replace("WEB_SECRET", secrets.token_hex(24))
        .replace("GENERATE_LOCALLY", secrets.token_hex(32))
    )
    with open(".env", "x") as f:
        f.write(text)
    print("Создан .env. Для локального запуска укажите DATABASE_URL своей базы.")
