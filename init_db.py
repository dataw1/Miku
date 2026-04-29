import psycopg2
from werkzeug.security import generate_password_hash

# Konfiguracja połączenia
DB_CONFIG = {
    'dbname': 'alarm',
    'user': 'postgres',       # domyślny użytkownik w pgAdmin
    'password': 'admin', # ZMIEŃ NA SWOJE HASŁO DO POSTGRESQL!
    'host': 'localhost',
    'port': '5432'
}

def init_db():
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        c = conn.cursor()

        # Tabela użytkowników (w PostgreSQL używamy SERIAL zamiast AUTOINCREMENT)
        c.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(20) NOT NULL
            )
        ''')

        # Tabela historii zdarzeń
        c.execute('''
            CREATE TABLE IF NOT EXISTS events (
                id SERIAL PRIMARY KEY,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                event_type VARCHAR(50) NOT NULL,
                description TEXT NOT NULL
            )
        ''')

        # Czyszczenie tabeli users (aby nie dublować kont przy testach)
        c.execute('TRUNCATE TABLE users RESTART IDENTITY CASCADE')

        # Generowanie haszy dla haseł
        admin_pass = generate_password_hash('admin123')
        user_pass = generate_password_hash('user123')

        # W PostgreSQL używamy %s zamiast ?
        c.execute('INSERT INTO users (username, password, role) VALUES (%s, %s, %s)', ('admin', admin_pass, 'admin'))
        c.execute('INSERT INTO users (username, password, role) VALUES (%s, %s, %s)', ('user', user_pass, 'user'))

        conn.commit()
        print("Baza danych PostgreSQL zainicjalizowana pomyślnie. Konta: admin / user.")
        
    except Exception as e:
        print(f"Błąd bazy danych: {e}")
    finally:
        if conn is not None:
            c.close()
            conn.close()

if __name__ == '__main__':
    init_db()