# Sistema de Gerenciamento Interno de Farmácia

Este projeto é um sistema web desenvolvido em **Django** para auxiliar no gerenciamento completo de uma farmácia. Ele oferece funcionalidades para controle de estoque de medicamentos, gestão de clientes, registro de vendas (pedidos) e geração de relatórios gerenciais detalhados com opções de exportação.

---

## Instalação

Crie a Virtual Environment.
Comando se seu IDE não criar sozinho, execute:
```bash
python -m venv venv
````

### Ativar o ambiente virtual

**No Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
```

**No Linux ou macOS:**

```bash
source .venv/bin/activate
```

Instale as dependências do Django:

```bash
pip install django
```

*(Nota: Certifique-se de instalar também as bibliotecas extras usadas no projeto, como `xhtml2pdf`, `openpyxl`, etc. Se houver um arquivo requirements.txt, use `pip install -r requirements.txt`)*.

Rode o projeto Django com:

```bash
python manage.py runserver
```

-----

## Configuração do Banco de Dados (Migrações)

As migrações (`migrations`) são a forma como o Django sincroniza as alterações que você faz nos seus modelos (`models.py`) com a estrutura do banco de dados.

**1. `makemigrations` (Criar as "Plantas")**

Toda vez que você alterar um modelo (criar uma nova tabela, adicionar um campo, etc.), você precisa gerar um novo arquivo de migração. Este comando compara seus modelos com as migrações existentes e cria os novos arquivos de "instruções".

```bash
python manage.py makemigrations
```

**2. `migrate` (Construir o Banco de Dados)**

Este comando executa os arquivos de migração que ainda não foram aplicados. Ele efetivamente constrói ou altera as tabelas no seu banco de dados (`db.sqlite3`). Você **deve** rodar este comando na primeira vez que configura o projeto e após cada `makemigrations`.

```bash
python manage.py migrate
```

**3. Criar um Superusuário**

Para acessar o painel de administração do Django, você precisa de um usuário administrador.

```bash
python manage.py createsuperuser
```

Siga as instruções para criar seu nome de usuário, e-mail e senha.

**4. Popular Banco de dados**

Adicione Medicamentos, Clientes, Tipo de venda e Vendedores fictícios usando o comando abaixo:

```bash
python repopulate_db.py
```

### Usuários comuns para teste:

  * **username:** vendedor1 | **senha:** 123
  * **username:** vendedor2 | **senha:** 123

-----

## Executando o Servidor de Desenvolvimento

Após configurar o banco de dados, você pode iniciar o servidor local.

```bash
python manage.py runserver
```

O sistema estará acessível em `http://127.0.0.1:8000/`.

-----

## Estrutura de URLs do Projeto

Abaixo estão as rotas (URLs) ativas do projeto, seus nomes (`name`) e suas respectivas funções. A maioria das rotas requer autenticação.

| URL | Nome da Rota (`name`) | Descrição |
| :--- | :--- | :--- |
| **Geral & Autenticação** | | |
| `/` | `home` | Página inicial. Redireciona para o dashboard se o usuário estiver logado. |
| `/admin/` | *(admin)* | Painel de Administração padrão do Django. |
| `/login/` | `login` | Página de login do sistema. |
| `/logout/` | `logout` | Realiza o logout do usuário. |
| `/dashboard/` | `dashboard` | Painel principal do sistema após o login. |
| `/recover/` | `recover` | Página para recuperação de senha. |
| `/registration/` | `registration` | Página de cadastro de novos usuários (funcionários). |
| **Clientes** | | |
| `/clientes/` | `listar_clientes` | Lista todos os clientes cadastrados. |
| `/clientes/cadastro/` | `create_cliente` | Formulário para cadastrar um novo cliente. |
| `/clientes/<int:pk>/editar` | `editar_cliente` | Edita dados de um cliente (`pk` é o ID). |
| `/clientes/<int:pk>/deletar/` | `deletar_cliente` | Confirmação de exclusão de um cliente. |
| **Medicamentos** | | |
| `/listar_medicamentos/` | `listar_medicamentos` | Lista o estoque de medicamentos. |
| `/listar_medicamentos/novo/` | `adicionar_medicamento` | Formulário para adicionar um novo medicamento. |
| `/listar_medicamentos/<int:pk>/editar/` | `editar_medicamento` | Edita um medicamento existente. |
| `/listar_medicamentos/<int:pk>/deletar/` | `deletar_medicamento` | Confirmação de exclusão de um medicamento. |
| `/medicamentos/filtros/` | `filtros_medicamentos` | Filtros avançados para busca de medicamentos. |
| **Pedidos (Vendas)** | | |
| `/pedidos/` | `listar_pedidos` | Histórico de pedidos realizados. |
| `/pedidos/criar/` | `criar_pedido` | PDV: Formulário para registrar uma nova venda. |
| `/pedidos/filtros/` | `filtros_pedidos` | Filtros avançados para busca de pedidos. |
| `/pedidos/<str:pk>/` | `detalhe_pedido` | Visualização detalhada de um pedido específico. |
| **Relatórios** | | |
| `/relatorios/cliente-medicamento/` | `relatorio_cliente_medicamento` | Relatório gerencial unificado. Visualiza em HTML e exporta para PDF ou Excel via parâmetros (`?format=pdf` ou `?format=xlsx`). |

-----

### Dicas de Manutenção do Banco de Dados

Para carregar o banco de dados em seu projeto pela primeira vez ou atualizar modelos:
`python manage.py makemigrations Farmacia`

**Caso precise resetar o banco de dados completamente (em caso de erros graves):**

1.  Delete a pasta `migrations` dentro do seu app `Farmacia`.
2.  Delete o arquivo `db.sqlite3` na raiz do projeto.
3.  Execute: `python manage.py makemigrations Farmacia`
4.  Execute: `python manage.py migrate`
5.  Execute: `python repopulate_db.py` (para recriar os dados fictícios).


