## instalação:

crie a Virtual Enviroment.  
Comando se seu ide não criar sozinho, execute:  
```bash
python -m venv venv
```
# Ativar o ambiente virtual
# No Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# No Linux ou macOS:
source .venv/bin/activate
```
instale as dependencias do django

``
pip install django
``
  
rode o projeto django com:  
```bash
python manage.py runserver
```

---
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

Adicione Medicamentos, Clientes, Tipo de venda e Vendedores ficticios usando o command abaixo

```bash
python repopulate_db.py
```
### User comum para teste: 
**username:** vendedor1  
**senha:** 123

**username:** vendedor2  
**senha:** 123


## Executando o Servidor de Desenvolvimento

Após configurar o banco de dados, você pode iniciar o servidor local.

```bash
python manage.py runserver
```

O sistema estará acessível em `http://127.0.0.1:8000/`.

## Estrutura de URLs do Projeto

Abaixo estão as principais rotas (URLs) do projeto, seus nomes e o que elas fazem. A maioria requer que o usuário esteja autenticado.

| URL                                             | Nome da Rota (`name`)         | Descrição                                                                                                                         |
| :---------------------------------------------- | :---------------------------- |:----------------------------------------------------------------------------------------------------------------------------------|
| `/`                                             | `home`                        | Página inicial. Redireciona para o dashboard se o usuário estiver logado.                                                         |
| `/admin/`                                       | *(admin)* | Painel de Administração padrão do Django.                                                                                         |
| `/login/`                                       | `login`                       | Página de login do sistema.                                                                                                       |
| `/logout/`                                      | `logout`                      | Realiza o logout do usuário e redireciona para a página inicial.                                                                  |
| `/dashboard/`                                   | `dashboard`                   | Painel principal do sistema após o login.                                                                                         |
| `/recover/`                                     | `recover`                     | Página (placeholder) para recuperação de senha.                                                                                   |
| `/registration/`                                | `registration`                | Página de criação de novos usuários do sistema (funcionários).                                                                    |
| **Clientes** |                               |                                                                                                                                   |
| `/clientes/`                                    | `listar_clientes`             | Lista todos os clientes com busca e paginação.                                                                                    |
| `/clientes/cadastro/`                           | `create_cliente`              | Formulário para cadastrar um novo cliente.                                                                                        |
| `/clientes/<int:pk>/editar`                     | `editar_cliente`              | Formulário para editar um cliente existente (`pk` é o ID numérico).                                                               |
| `/clientes/<int:pk>/deletar/`                   | `deletar_cliente`             | Página de confirmação para deletar um cliente (`pk` é o ID numérico).                                                             |
| **Medicamentos** |                               |                                                                                                                                   |
| `/listar_medicamentos/`                         | `listar_medicamentos`         | Lista todos os medicamentos.                                                                                                      |
| `/listar_medicamentos/novo/`                    | `adicionar_medicamento`       | Formulário para adicionar um novo medicamento.                                                                                    |
| `/listar_medicamentos/<int:pk>/editar/`         | `editar_medicamento`          | Formulário para editar um medicamento (`pk` é o ID numérico).                                                                     |
| `/listar_medicamentos/<int:pk>/deletar/`        | `deletar_medicamento`         | Página de confirmação para deletar um medicamento (`pk` é o ID numérico).                                                         |
| `/medicamentos/filtros/`                        | `filtros_medicamentos`        | Página com filtros avançados para a lista de medicamentos.                                                                        |
| **Pedidos** |                               |                                                                                                                                   |
| `/pedidos/`                                     | `listar_pedidos`              | Lista o histórico de todos os pedidos realizados, com filtro de data.                                                             |
| `/pedidos/criar/`                               | `criar_pedido`                | Formulário para registrar um novo pedido/venda.                                                                                   |
| `/pedidos/filtros/`                             | `filtros_pedidos`             | Página com filtros avançados para a lista de pedidos.                                                                             |
| `/pedidos/<str:pk>/`                            | `detalhe_pedido`              | Exibe os detalhes completos de um pedido específico (`pk` é o número do pedido em formato string).                                |
| **Relatórios** |                               |                                                                                                                                   |
| `/relatorios/cliente-medicamento/`              | `relatorio_cliente_medicamento` | Exibe o relatório de pedidos com opção de filtros avançado e export data. Aceita `?format=pdf` ou `?format=xlsx` para exportação. |

### URL de uso no VsCode: 
**http://127.0.0.1:8000** 

Para carregar o banco de dados em seu projeto:  python manage.py makemigrations Farmacia.
Caso queira atualizar algo no banco:
**as vezes so o comando "python manage.py migrate" já é suficiente, em caso de erro realize o passo a passo**
-Delete a pasta migrations dentro do seu app farmacia.
-Delete o arquivo db.sqlite3 na raiz do projeto para começar com um banco de dados limpo.
-Execute o comando "python manage.py makemigrations Farmacia".
-Depois "python manage.py migrate" 