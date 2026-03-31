
from flask import Flask, request, render_template_string
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "motdepasse123"  # FAILLE : Secret en dur dans le code

# Initialisation de la base de données
def init_db():
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            password TEXT,
            email TEXT,
            role TEXT DEFAULT 'user'
        )
    ''')
    cursor.execute('''
        INSERT OR IGNORE INTO users (id, username, password, email, role)
        VALUES
            (1, 'admin', 'admin123', 'admin@example.com', 'admin'),
            (2, 'alice', 'password', 'alice@example.com', 'user'),
            (3, 'bob', 'bob2024', 'bob@example.com', 'user')
    ''')
    conn.commit()
    conn.close()

# Page d'accueil
@app.route('/')
def index():
    return render_template_string('''
    <html>
    <head><title>Mon Application</title></head>
    <body>
        <h1>Bienvenue sur notre application</h1>
        <ul>
            <li><a href="/login">Connexion</a></li>
            <li><a href="/search">Recherche</a></li>
            <li><a href="/profile?user=admin">Profil admin</a></li>
            <li><a href="/comment">Commentaires</a></li>
        </ul>
    </body>
    </html>
    ''')

# FAILLE : Injection SQL
@app.route('/login', methods=['GET', 'POST'])
def login():
    message = ""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()
        # FAILLE : Concaténation directe dans la requête SQL
        query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
        cursor.execute(query)
        user = cursor.fetchone()
        conn.close()
        if user:
            message = f"Bienvenue {user[1]} ! Rôle : {user[4]}"
        else:
            message = "Identifiants incorrects"
    return render_template_string('''
    <html>
    <body>
        <h2>Connexion</h2>
        <form method="POST">
            <label>Utilisateur :</label><br>
            <input type="text" name="username"><br>
            <label>Mot de passe :</label><br>
            <input type="text" name="password"><br><br>
            <!-- FAILLE : Le champ password est de type "text" -->
            <button type="submit">Se connecter</button>
        </form>
        <p>{{ message }}</p>
    </body>
    </html>
    ''', message=message)

# FAILLE : XSS (Cross-Site Scripting)
@app.route('/search')
def search():
    query = request.args.get('q', '')
    return render_template_string('''
    <html>
    <body>
        <h2>Recherche</h2>
        <form method="GET">
            <input type="text" name="q" value="''' + query + '''">
            <button type="submit">Chercher</button>
        </form>
        <p>Résultat pour : ''' + query + '''</p>
    </body>
    </html>
    ''')

# FAILLE : IDOR (Insecure Direct Object Reference)
@app.route('/profile')
def profile():
    username = request.args.get('user', '')
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    cursor.execute(f"SELECT username, email, role FROM users WHERE username='{username}'")
    user = cursor.fetchone()
    conn.close()
    if user:
        return render_template_string('''
        <html>
        <body>
            <h2>Profil utilisateur</h2>
            <p><strong>Nom :</strong> {{ user[0] }}</p>
            <p><strong>Email :</strong> {{ user[1] }}</p>
            <p><strong>Rôle :</strong> {{ user[2] }}</p>
            <a href="/">Retour</a>
        </body>
        </html>
        ''', user=user)
    return "Utilisateur non trouvé", 404

# FAILLE : XSS stocké
@app.route('/comment', methods=['GET', 'POST'])
def comment():
    comments_file = 'comments.txt'
    if request.method == 'POST':
        new_comment = request.form.get('comment', '')
        # FAILLE : Aucune validation ni échappement du commentaire
        with open(comments_file, 'a') as f:
            f.write(new_comment + '\n')
    comments = []
    if os.path.exists(comments_file):
        with open(comments_file, 'r') as f:
            comments = f.readlines()
    # FAILLE : Affichage direct du contenu sans échappement
    comments_html = ''.join([f'<li>{c}</li>' for c in comments])
    return render_template_string('''
    <html>
    <body>
        <h2>Commentaires</h2>
        <form method="POST">
            <textarea name="comment" rows="3" cols="40"></textarea><br>
            <button type="submit">Publier</button>
        </form>
        <ul>''' + comments_html + '''</ul>
        <a href="/">Retour</a>
    </body>
    </html>
    ''')

if __name__ == '__main__':
    init_db()
    # FAILLE : Mode debug activé en production
    app.run(debug=True, host='0.0.0.0', port=5000)