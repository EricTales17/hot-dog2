from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3

app = Flask(__name__)
app.secret_key = "papa_lanches_key"

def conectar():
    conn = sqlite3.connect('papalanches.db')
    conn.row_factory = sqlite3.Row # Permite acessar colunas pelo nome
    return conn

# --- ROTAS DE ACESSO ---
@app.route('/')
def index():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login():
    user = request.form.get('username')
    senha = request.form.get('senha')
    
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM usuarios WHERE username = ? AND senha = ?', (user, senha))
    dados = cursor.fetchone()
    conn.close()

    if dados:
        session['user_id'] = dados['id']
        session['user_nome'] = dados['username']
        session['user_tipo'] = dados['tipo']
        
        if dados['tipo'] == 'admin':
            return redirect(url_for('admin_painel'))
        return redirect(url_for('cliente_painel'))
    
    flash("Usuário ou senha inválidos!")
    return redirect(url_for('index'))

# --- PAINEL CLIENTE ---
@app.route('/cliente')
def cliente_painel():
    conn = conectar()
    lanches = conn.execute('SELECT * FROM produtos').fetchall()
    pedidos = conn.execute('''SELECT p.nome, v.quantidade, v.total, v.data_venda 
                              FROM vendas v JOIN produtos p ON v.produto_id = p.id
                              WHERE v.usuario_id = ?''', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('cliente.html', lanches=lanches, pedidos=pedidos)

@app.route('/fazer_pedido/<int:id>', methods=['POST'])
def fazer_pedido(id):
    qtd = int(request.form.get('quantidade'))
    conn = conectar()
    prod = conn.execute('SELECT * FROM produtos WHERE id = ?', (id,)).fetchone()
    
    if prod and prod['estoque'] >= qtd:
        total = prod['preco'] * qtd
        conn.execute('UPDATE produtos SET estoque = estoque - ? WHERE id = ?', (qtd, id))
        conn.execute('INSERT INTO vendas (usuario_id, produto_id, quantidade, total, data_venda) VALUES (?,?,?,?,?)',
                     (session['user_id'], id, qtd, total, "13/04/2026")) # Simplificando data
        conn.commit()
    conn.close()
    return redirect(url_for('cliente_painel'))

# --- PAINEL ADMIN ---
@app.route('/admin', methods=['GET', 'POST'])
def admin_painel():
    conn = conectar()
    if request.method == 'POST':
        nome = request.form.get('nome')
        preco = request.form.get('preco')
        estoque = request.form.get('estoque')
        conn.execute('INSERT INTO produtos (nome, preco, estoque) VALUES (?,?,?)', (nome, preco, estoque))
        conn.commit()
    
    produtos = conn.execute('SELECT * FROM produtos').fetchall()
    conn.close()
    return render_template('admin.html', produtos=produtos)

if __name__ == '__main__':
    app.run(debug=True)