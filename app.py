from flask import Flask, render_template, request, redirect, url_for, session, flash
import psycopg2
import psycopg2.extras
from werkzeug.security import check_password_hash

app = Flask(__name__)
app.secret_key = 'super_sekretny_klucz_zmien_go_w_produkcji'

system_armed = False

DB_CONFIG = {
    'dbname': 'alarm',
    'user': 'postgres',       
    'password': 'admin', # ZMIEŃ NA SWOJE HASŁO DO POSTGRESQL!
    'host': 'localhost',
    'port': '5432'
}

def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)

def log_event(event_type, description):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT INTO events (event_type, description) VALUES (%s, %s)', (event_type, description))
    conn.commit()
    c.close()
    conn.close()

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        # DictCursor pozwala na odwoływanie się jak do słownika np. user['password']
        c = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        c.execute('SELECT * FROM users WHERE username = %s', (username,))
        user = c.fetchone()
        c.close()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            log_event('Logowanie', f'Użytkownik {username} zalogował się do systemu.')
            
            if user['role'] == 'admin':
                return redirect(url_for('admin_panel'))
            else:
                return redirect(url_for('user_panel'))
        else:
            flash('Nieprawidłowa nazwa użytkownika lub hasło!')

    return render_template('login.html')

@app.route('/user')
def user_panel():
    if 'user_id' not in session or session['role'] != 'user':
        return redirect(url_for('login'))
    return render_template('user_panel.html', username=session['username'], armed=system_armed)

@app.route('/admin')
def admin_panel():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    c = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    c.execute('SELECT * FROM events ORDER BY timestamp DESC LIMIT 20')
    events = c.fetchall()
    
    c.execute('SELECT id, username, role FROM users')
    users = c.fetchall()
    
    c.close()
    conn.close()
    
    return render_template('admin_panel.html', username=session['username'], armed=system_armed, events=events, users=users)

@app.route('/toggle_alarm', methods=['POST'])
def toggle_alarm():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    global system_armed
    system_armed = not system_armed
    
    stan = "UZBROJONY" if system_armed else "ROZBROJONY"
    log_event('Zmiana Stanu', f'Użytkownik {session["username"]} zmienił stan alarmu na: {stan}')
    
    if session['role'] == 'admin':
        return redirect(url_for('admin_panel'))
    return redirect(url_for('user_panel'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)