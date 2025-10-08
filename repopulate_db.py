# repopulate_db.py
import os
import sys
import subprocess
import django
import random

try:
    # sys.executable é o caminho para o interpretador Python que está rodando este script
    # Usar '-m pip' garante que estamos usando o pip deste ambiente específico
    comando = [sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt']

    print(f"Instalando dependências do arquivo: {'requirements.txt'}")
    print(f"Executando comando: {' '.join(comando)}")

    # subprocess.check_call executa o comando e irá gerar um erro (exceção)
    # se o pip retornar um status de falha.
    subprocess.check_call(comando)

    print("\n✅ Dependências instaladas com sucesso!")
    # return True

except subprocess.CalledProcessError as e:
    print(f"❌ Erro ao instalar dependências. O pip retornou o erro: {e}")
    # return False

from faker import Faker
from django.db import transaction

# --- CONFIGURAÇÃO ESSENCIAL DO DJANGO ---
# Garante que o script tenha acesso ao ambiente e aos modelos do seu projeto.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Farmacia.settings')
django.setup()
# --- FIM DA CONFIGURAÇÃO ---

# Agora podemos importar os modelos e outras ferramentas do Django
from Farmacia.models import TipoVenda, Medicamento, Cliente, Pedido, ItemPedido, Receita
from usersApp.models import CustomUser

# Instancia o Faker para gerar dados em português do Brasil
fake = Faker('pt_BR')


def limpar_dados():
    """Apaga todos os dados existentes nos modelos para recomeçar do zero."""
    print("Limpando banco de dados...")
    # A ordem da deleção é importante para respeitar as chaves estrangeiras
    ItemPedido.objects.all().delete()
    Pedido.objects.all().delete()
    Receita.objects.all().delete()
    Medicamento.objects.all().delete()
    Cliente.objects.all().delete()
    TipoVenda.objects.all().delete()
    # Apaga usuários que não são superusuários
    CustomUser.objects.filter(is_superuser=False).delete()
    print("Limpeza concluída.")


def criar_tipos_venda():
    """Cria os tipos de venda padrão usando get_or_create para evitar duplicatas."""
    print("Criando Tipos de Venda...")
    tipos = ["Venda Livre", "Receita Simples", "Receita Controlada (C1)", "Antibiótico (Retenção de Receita)"]
    lista_de_tipos = []
    for tipo_desc in tipos:
        tipo_obj, created = TipoVenda.objects.get_or_create(descricao=tipo_desc)
        lista_de_tipos.append(tipo_obj)
    print(f"{len(lista_de_tipos)} Tipos de Venda prontos.")
    return lista_de_tipos


def criar_clientes(quantidade=100):
    """Cria uma quantidade definida de clientes com dados falsos."""
    print(f"Criando {quantidade} Clientes...")
    clientes_para_criar = []
    # Usamos um set para garantir que os CPFs gerados sejam únicos
    cpfs_gerados = set()
    while len(clientes_para_criar) < quantidade:
        cpf = fake.cpf()
        if cpf not in cpfs_gerados:
            cpfs_gerados.add(cpf)
            cliente = Cliente(
                nome=fake.name(),
                cpf=cpf,
                telefone=fake.phone_number(),
                email=fake.email(),
                dtNascimento=fake.date_of_birth(minimum_age=18, maximum_age=90)
            )
            clientes_para_criar.append(cliente)

    # bulk_create é muito mais rápido para inserir muitos objetos de uma vez
    Cliente.objects.bulk_create(clientes_para_criar)
    print(f"{quantidade} Clientes criados.")


def criar_medicamentos(quantidade=150):
    """Cria uma quantidade definida de medicamentos."""
    print(f"Criando {quantidade} Medicamentos...")
    tipos_venda = list(TipoVenda.objects.all())
    if not tipos_venda:
        print("ERRO: Tipos de Venda não encontrados. Execute criar_tipos_venda() primeiro.")
        return

    medicamentos_para_criar = []
    for _ in range(quantidade):
        nome_medicamento = f"{fake.word().capitalize()}med {random.randint(10, 500)}mg"
        medicamento = Medicamento(
            nome=nome_medicamento,
            dosagem=f"{random.choice(['10mg', '25mg', '50mg', '100mg', '250mg/5mL'])}",
            quantidade=random.randint(20, 500),
            preco=round(random.uniform(7.50, 450.00), 2),
            tipo_venda=random.choice(tipos_venda)
        )
        medicamentos_para_criar.append(medicamento)

    Medicamento.objects.bulk_create(medicamentos_para_criar)
    print(f"{quantidade} Medicamentos criados.")


def criar_vendedores(quantidade=2):
    """Cria usuários de teste que podem atuar como vendedores."""
    print(f"Criando {quantidade} Vendedores (Usuários)...")

    # Vendedor 1
    if not CustomUser.objects.filter(username='vendedor1').exists():
        user1 = CustomUser.objects.create_user(
            username='vendedor1',
            password='123',  # Senha simples para teste
            first_name='Ana',
            last_name='Silva',
            cargo='FARMACEUTICO'
        )
        print(" -> Usuário 'vendedor1' criado com senha '123'.")

    # Vendedor 2
    if not CustomUser.objects.filter(username='vendedor2').exists():
        user2 = CustomUser.objects.create_user(
            username='vendedor2',
            password='123',
            first_name='Bruno',
            last_name='Costa',
            cargo='BALCONISTA'
        )
        print(" -> Usuário 'vendedor2' criado com senha '123'.")

    print(f"{quantidade} Vendedores prontos.")


# --- PONTO DE PARTIDA DO SCRIPT ---
if __name__ == '__main__':
    # A ordem de execução é importante!
    limpar_dados()
    criar_tipos_venda()
    criar_clientes()
    criar_medicamentos()
    criar_vendedores()

    print("\nBanco de dados repopulado com sucesso!")