# Sistema de Ocorrências

Site para registrar e consultar ocorrências disciplinares de alunos, com áreas separadas para professores e alunos. Projeto escolar desenvolvido em 2025.

## Funcionalidades

**Professores**
- Criam salas e adicionam alunos
- Registram ocorrências por tipo e descrição

**Alunos**
- Consultam o próprio histórico
- Filtram ocorrências por tipo, professor e descrição

## Tecnologias

Python, Flask, Flask-Login, Jinja2, MySQL, HTML, CSS e JavaScript.

## Como executar

Requisitos: Python 3 e MySQL.

1. Crie o banco executando o script `banco.sql` no MySQL.
2. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

3. Defina as variáveis de ambiente:

   | Variável | Para que serve | Padrão |
   |---|---|---|
   | `SECRET_KEY` | Assina as sessões de login | aleatória a cada execução |
   | `CODIGO_PROFESSOR` | Código exigido no cadastro de professores | vazio (cadastro desativado) |
   | `DB_HOST` | Endereço do MySQL | `127.0.0.1` |
   | `DB_USER` | Usuário do MySQL | `root` |
   | `DB_PASSWORD` | Senha do MySQL | vazia |
   | `DB_NAME` | Nome do banco | `OcorrenciasdaEscola` |
   | `FLASK_DEBUG` | `1` ativa o modo de desenvolvimento | desativado |

4. Inicie com `python main.py` e abra http://127.0.0.1:5000.

## Segurança

- Senhas guardadas com hash (Werkzeug)
- Consultas SQL parametrizadas
- Páginas protegidas por login e por tipo de usuário

## Próximos passos

- Proteção contra CSRF nos formulários
- Validação dos dados também no servidor
- Opção de sair da conta
- Testes automatizados
