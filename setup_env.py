from pathlib import Path
import secrets
if not Path('.env').exists():
    text=Path('.env.example').read_text().replace('YOUR_PASSWORD',secrets.token_hex(16)).replace('GENERATE_LOCALLY',secrets.token_hex(32))
    with open('.env','x') as f:f.write(text)
    print('Создан .env. Для локального запуска укажите DATABASE_URL своей базы.')
