from flask import Flask, request, jsonify
from flask_cors import CORS
from flasgger import Swagger
import sqlite3
import os

app = Flask(__name__)
CORS(app)  # Permite que o front-end acesse a API
swagger = Swagger(app)

# Função para conectar ao banco
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

# Criar tabela se não existir
def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS livros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL,
            dono TEXT NOT NULL,
            deseja_trocar_por TEXT NOT NULL,
            data_cadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# Rota: Listar todos os livros
@app.route('/livros', methods=['GET'])
def get_livros():
    """
    Retorna todos os livros cadastrados
    ---
    responses:
      200:
        description: Lista de livros
        schema:
          type: array
          items:
            type: object
            properties:
              id:
                type: integer
              titulo:
                type: string
              autor:
                type: string
              dono:
                type: string
              deseja_trocar_por:
                type: string
              data_cadastro:
                type: string
    """
    conn = get_db_connection()
    livros = conn.execute('SELECT * FROM livros').fetchall()
    conn.close()
    return jsonify([dict(livro) for livro in livros])

# Rota: Obter livro por ID
@app.route('/livros/<int:id>', methods=['GET'])
def get_livro(id):
    """
    Retorna um livro específico pelo ID
    ---
    parameters:
      - name: id
        in: path
        type: integer
        required: true
        description: ID do livro
    responses:
      200:
        description: Livro encontrado
      404:
        description: Livro não encontrado
    """
    conn = get_db_connection()
    livro = conn.execute('SELECT * FROM livros WHERE id = ?', (id,)).fetchone()
    conn.close()
    if livro is None:
        return jsonify({'error': 'Livro não encontrado'}), 404
    return jsonify(dict(livro))

# Rota: Cadastrar novo livro (POST)
@app.route('/livros', methods=['POST'])
def add_livro():
    """
    Cadastra um novo livro
    ---
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            titulo:
              type: string
            autor:
              type: string
            dono:
              type: string
            deseja_trocar_por:
              type: string
    responses:
      201:
        description: Livro cadastrado com sucesso
      400:
        description: Dados inválidos
    """
    data = request.get_json()
    if not data or not all(k in data for k in ('titulo', 'autor', 'dono', 'deseja_trocar_por')):
        return jsonify({'error': 'Dados incompletos'}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO livros (titulo, autor, dono, deseja_trocar_por)
        VALUES (?, ?, ?, ?)
    ''', (data['titulo'], data['autor'], data['dono'], data['deseja_trocar_por']))
    livro_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return jsonify({'id': livro_id, 'message': 'Livro cadastrado com sucesso!'}), 201

# Rota: Sugerir trocas
@app.route('/trocas', methods=['GET'])
def sugerir_trocas():
    """
    Retorna sugestões de trocas entre usuários
    ---
    responses:
      200:
        description: Lista de sugestões de troca
        schema:
          type: array
          items:
            type: object
            properties:
              usuario1:
                type: string
              livro1:
                type: string
              usuario2:
                type: string
              livro2:
                type: string
    """
    conn = get_db_connection()
    livros = conn.execute('SELECT * FROM livros').fetchall()
    sugestoes = []

    for livro_a in livros:
        for livro_b in livros:
            if livro_a['id'] != livro_b['id'] and \
               livro_a['titulo'] == livro_b['deseja_trocar_por'] and \
               livro_b['titulo'] == livro_a['deseja_trocar_por']:
                sugestoes.append({
                    'usuario1': livro_a['dono'],
                    'livro1': livro_a['titulo'],
                    'usuario2': livro_b['dono'],
                    'livro2': livro_b['titulo']
                })

    conn.close()
    return jsonify(sugestoes)

if __name__ == '__main__':
    app.run(debug=True)