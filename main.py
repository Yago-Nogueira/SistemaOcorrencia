import hmac
import os
import secrets

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, UserMixin, login_required, current_user
import mysql.connector
from mysql.connector import Error
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
# Em produção, defina SECRET_KEY no ambiente. Sem ela, uma chave aleatória é
# criada a cada execução e as sessões são encerradas quando o servidor reinicia.
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
# Código exigido no cadastro de professores. Sem ele, o cadastro fica desativado.
app.config['CODIGO_PROFESSOR'] = os.environ.get('CODIGO_PROFESSOR', '')
lm = LoginManager(app)
lm.login_view = 'escolher_login'

class Professor(UserMixin):
    def __init__(self, id, nome):
        self.id = id
        self.nome = nome

    def get_id(self):
        return f"prof-{self.id}"

class Aluno(UserMixin):
    def __init__(self, id, matricula, nome):
        self.id = id
        self.matricula = matricula
        self.nome = nome

    def get_id(self):
        return f"aluno-{self.id}"

@lm.user_loader
def load_user(user_id):
    prefixo, _, id_real = user_id.partition('-')
    conn = conectar()
    if not conn:
        return None
        
    cursor = conn.cursor(dictionary=True)
    usuario_db = None

    if prefixo == 'prof':
        cursor.execute("SELECT id, nome FROM professores WHERE id = %s", (id_real,))
        usuario_db = cursor.fetchone()
        conn.close()
        if usuario_db:
            return Professor(id=usuario_db['id'], nome=usuario_db['nome'])
            
    elif prefixo == 'aluno':
        cursor.execute("SELECT id, matricula, nome FROM alunos WHERE id = %s", (id_real,))
        usuario_db = cursor.fetchone()
        conn.close()
        if usuario_db:
            return Aluno(id=usuario_db['id'], matricula=usuario_db['matricula'], nome=usuario_db['nome'])

    return None

def conectar():
    try:
        connection = mysql.connector.connect(
            host=os.environ.get('DB_HOST', '127.0.0.1'),
            user=os.environ.get('DB_USER', 'root'),
            password=os.environ.get('DB_PASSWORD', ''),
            database=os.environ.get('DB_NAME', 'OcorrenciasdaEscola')
        )
        return connection
    except Error as erro:
        app.logger.error("Erro na conexão com o banco: %s", erro)
        return None


@app.route('/', methods=['GET'])
def escolher_login():
        return render_template('EscolhaLogin.html')
        

@app.route('/TelaCadastroAluno',methods=['GET', 'POST'])
def cadastro_aluno():
    if request.method == 'GET':
        return render_template('TelaCadastroAluno.html')

    elif request.method == 'POST':
        nome = request.form['nome']
        turma = request.form['turma']
        curso = request.form['curso']
        matricula = request.form['matricula']
        senha_pura = request.form['password'] 

        senha_hash = generate_password_hash(senha_pura)
            
        conn = conectar()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id FROM turmas WHERE nome = %s", (turma,))
            turma_existente = cursor.fetchone()
            
            turma_id_final = None
            if turma_existente:
                turma_id_final = turma_existente['id']
            else:
                cursor.execute("INSERT INTO turmas (nome) VALUES (%s)", (turma,))
                turma_id_final = cursor.lastrowid
            try:
                cursor.execute(
                    "INSERT INTO alunos (nome, matricula, curso, senha, turma_id) VALUES (%s, %s, %s, %s, %s)",
                    (nome, matricula, curso, senha_hash, turma_id_final)
                )
                conn.commit()
            except mysql.connector.IntegrityError:
                flash("Esta matrícula já está cadastrada.", "danger")
                return redirect(url_for('cadastro_aluno'))
            finally:
                conn.close()
        return redirect(url_for('login_aluno'))
    
@app.route('/TelaCadastroProfessor', methods=['GET', 'POST'])
def cadastro_professor():
    if request.method == 'GET':
        return render_template('TelaCadastroProf.html')

    elif request.method == 'POST':
        nome = request.form['nome']
        disciplina = request.form['disciplina']
        email = request.form['email']
        telefone = request.form['telefone']
        senha_pura = request.form['password']

        codigo_esperado = app.config['CODIGO_PROFESSOR']
        codigo_informado = request.form.get('codigo', '')
        if not codigo_esperado or not hmac.compare_digest(codigo_informado.encode(), codigo_esperado.encode()):
            flash("Código de professor inválido. Solicite o código à escola.", "danger")
            return redirect(url_for('cadastro_professor'))

        senha_hash = generate_password_hash(senha_pura)

        conn = conectar()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO professores (nome, disciplina, email, telefone, senha) VALUES (%s, %s, %s, %s, %s)",
                    (nome, disciplina, email, telefone, senha_hash)
                )
                conn.commit()
            except mysql.connector.IntegrityError:
                flash("Este e-mail já está cadastrado.", "danger")
                return redirect(url_for('cadastro_professor'))
            finally:
                conn.close()
        return redirect(url_for('login_professor'))

@app.route('/TelaLoginAluno', methods=['GET', 'POST'])
def login_aluno():
    if request.method == 'GET':
        return render_template('TelaLoginAluno.html')
    elif request.method == 'POST':
        matricula = request.form['matricula']
        senha_digitada = request.form['password']

        conn = conectar()
        if conn:
            cursor = conn.cursor(dictionary=True) 
            cursor.execute("SELECT * FROM alunos WHERE matricula = %s", (matricula,))
            aluno_db = cursor.fetchone()
            conn.close()

            if aluno_db and check_password_hash(aluno_db['senha'], senha_digitada):
                aluno_logado = Aluno(id=aluno_db['id'], matricula=aluno_db['matricula'], nome=aluno_db['nome'])
                login_user(aluno_logado)
                return redirect(url_for('minhas_ocorrencias'))

            flash("Matrícula ou senha incorreta.", "danger")
        else:
            flash("Não foi possível conectar ao banco de dados.", "danger")
        return redirect(url_for('login_aluno'))


@app.route('/TelaLoginProfessor', methods=['GET', 'POST'])
def login_professor():
    if request.method == 'GET':
        return render_template('TelaLoginProf.html')
    elif request.method == 'POST':
        email = request.form['email']
        senha_digitada = request.form['password']

        professor_db = None
        conn = conectar()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT * FROM professores WHERE email = %s", (email,))
            professor_db = cursor.fetchone()
            conn.close()

        if professor_db and check_password_hash(professor_db['senha'], senha_digitada):
            professor_logado = Professor(id=professor_db['id'], nome=professor_db['nome'])
            login_user(professor_logado)
            return redirect(url_for('minhas_turmas'))
        else:
            flash("E-mail ou senha incorretos.", "danger")
            return redirect(url_for('login_professor'))
        
@app.route('/Turmas')
@login_required
def minhas_turmas():
    if not isinstance(current_user, Professor):
        return redirect(url_for('escolher_login'))

    conn = conectar()
    if not conn:
        return render_template('professor.html', turmas=[], salas=[])

    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("""SELECT t.id, t.nome FROM turmas t JOIN professores_turmas pt ON t.id = pt.turma_id WHERE pt.professor_id = %s ORDER BY t.nome""", (current_user.id,))
    turmas_do_professor = cursor.fetchall()
    
    cursor.execute("""SELECT id, nome FROM salas WHERE professor_id = %s ORDER BY nome""", (current_user.id,))
    salas_do_professor = cursor.fetchall()
    
    conn.close()

    return render_template('professor.html', turmas=turmas_do_professor, salas=salas_do_professor)


@app.route('/AddSala', methods=['GET', 'POST'])
@login_required
def adicionar_sala():
    if not isinstance(current_user, Professor):
        return redirect(url_for('escolher_login'))

    if request.method == 'POST':
        nome_sala = request.form.get('nome_sala')

        if not nome_sala:
            return redirect(url_for('adicionar_sala'))

        conn = conectar()
        if conn:
            cursor = conn.cursor()
            try:
                cursor.execute(
                    "INSERT INTO salas (nome, professor_id) VALUES (%s, %s)",
                    (nome_sala, current_user.id)
                )
                conn.commit()
            except mysql.connector.IntegrityError:
                flash(f"A sala '{nome_sala}' já existe.", "warning")
            finally:
                conn.close()
        
        return redirect(url_for('minhas_turmas'))

    return render_template('AddSala.html')

@app.route('/sala/<int:sala_id>')
@login_required
def ver_alunos(sala_id):
    if not isinstance(current_user, Professor):
        return redirect(url_for('escolher_login'))

    conn = conectar()
    if not conn:
        return "Erro de conexão", 500
    
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT id, nome FROM salas WHERE id = %s AND professor_id = %s", (sala_id, current_user.id))
    sala = cursor.fetchone()
    
    if not sala:
        return redirect(url_for('minhas_turmas'))
        
    cursor.execute("""SELECT a.id, a.nome, a.matricula FROM alunos a JOIN alunos_salas als ON a.id = als.aluno_id WHERE als.sala_id = %s ORDER BY a.nome """, (sala_id,))
    alunos = cursor.fetchall()
    
    conn.close()
    
    return render_template('Alunos.html', sala=sala, alunos=alunos)


@app.route('/sala/<int:sala_id>/adicionar', methods=['GET', 'POST'])
@login_required
def adicionar_aluno(sala_id):
    if not isinstance(current_user, Professor):
        return redirect(url_for('escolher_login'))

    conn = conectar()
    if not conn:
        return "Erro de conexão", 500
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, nome FROM salas WHERE id = %s AND professor_id = %s", (sala_id, current_user.id))
    sala = cursor.fetchone()
    if not sala:
        conn.close()
        return redirect(url_for('minhas_turmas'))

    if request.method == 'POST':
        ids_alunos_selecionados = request.form.getlist('aluno_ids')
        if ids_alunos_selecionados:
            dados_para_inserir = [(sala_id, aluno_id) for aluno_id in ids_alunos_selecionados]
            cursor.executemany("INSERT IGNORE INTO alunos_salas (sala_id, aluno_id) VALUES (%s, %s)", dados_para_inserir)
            conn.commit()
        conn.close()
        return redirect(url_for('ver_alunos', sala_id=sala_id))

    cursor.execute("""SELECT id, nome, matricula FROM alunos WHERE id NOT IN (SELECT aluno_id FROM alunos_salas WHERE sala_id = %s) ORDER BY nome """, (sala_id,))
    alunos_disponiveis = cursor.fetchall()
    conn.close()
    
    return render_template('AddAluno.html', sala=sala, alunos=alunos_disponiveis)


@app.route('/sala/<int:sala_id>/aluno/<int:aluno_id>/ocorrencia', methods=['GET', 'POST'])
@login_required
def registrar_ocorrencia(sala_id, aluno_id):
    if not isinstance(current_user, Professor):
        return redirect(url_for('escolher_login'))

    conn = conectar()
    if not conn:
        return "Erro de conexão", 500
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT id, nome FROM salas WHERE id = %s AND professor_id = %s", (sala_id, current_user.id))
    sala = cursor.fetchone()
    if not sala:
        conn.close()
        return redirect(url_for('minhas_turmas'))

    cursor.execute("SELECT id, nome, matricula FROM alunos WHERE id = %s", (aluno_id,))
    aluno = cursor.fetchone()
    if not aluno:
        conn.close()
        return redirect(url_for('ver_alunos', sala_id=sala_id))

    if request.method == 'POST':
        tipo_ocorrencia = request.form.get('tipo')
        descricao = request.form.get('descricao')
        data_atual = datetime.now().date()

        if not tipo_ocorrencia or not descricao:
            conn.close()
            return render_template('AddOcorrencia.html', sala=sala, aluno=aluno)
        

        cursor.execute("""INSERT INTO ocorrencias (aluno_id, professor_id, data, tipo, descricao) VALUES (%s, %s, %s, %s, %s)""", (aluno['id'], current_user.id, data_atual, tipo_ocorrencia, descricao))
        conn.commit()
        conn.close()
        
        return redirect(url_for('ver_alunos', sala_id=sala_id))

    conn.close()
    return render_template('AddOcorrencia.html', sala=sala, aluno=aluno)

@app.route('/Ocorrencias')
@login_required
def minhas_ocorrencias():
    if not isinstance(current_user, Aluno):
        return redirect(url_for('escolher_login'))

    conn = conectar()
    if not conn:
        return "Erro de conexão", 500
    cursor = conn.cursor(dictionary=True)

    filtro_tipo = request.args.get('tipo', '')
    filtro_professor_id = request.args.get('professor_id', '')
    filtro_descricao = request.args.get('descricao', '')

    sql_query = """ SELECT o.id, o.tipo, o.descricao, o.data, p.nome AS professor_nome, p.disciplina AS professor_disciplina, p.id AS professor_id FROM ocorrencias o JOIN professores p ON o.professor_id = p.id WHERE o.aluno_id = %s"""
    params = [current_user.id]

    if filtro_tipo:
        sql_query += " AND o.tipo = %s"
        params.append(filtro_tipo)
    
    if filtro_professor_id:
        sql_query += " AND o.professor_id = %s"
        params.append(filtro_professor_id)

    if filtro_descricao:
        sql_query += " AND o.descricao LIKE %s"
        params.append(f"%{filtro_descricao}%")

    sql_query += " ORDER BY o.data DESC"

    cursor.execute(sql_query, tuple(params))
    ocorrencias_filtradas = cursor.fetchall()

    cursor.execute("""SELECT DISTINCT o.tipo FROM ocorrencias o WHERE o.aluno_id = %s ORDER BY o.tipo""", (current_user.id,))
    tipos_distintos = cursor.fetchall()

    cursor.execute("""SELECT DISTINCT p.id, p.nome FROM ocorrencias o JOIN professores p ON o.professor_id = p.id WHERE o.aluno_id = %s ORDER BY p.nome""", (current_user.id,))
    professores_distintos = cursor.fetchall()

    conn.close()

    return render_template(
        'Ocorrencias.html', ocorrencias=ocorrencias_filtradas, tipos_distintos=tipos_distintos, professores_distintos=professores_distintos, filtros_ativos={
            'tipo': filtro_tipo,
            'professor_id': filtro_professor_id,
            'descricao': filtro_descricao
        }
    )



    
if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
