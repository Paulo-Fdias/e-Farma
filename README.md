## instalação:

crie a Virtual Enviroment.  
Comando se seu ide não criar sozinho, execute:  
```bash
python -m venv venv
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

### User comum para teste: 
**username:** caracomum  
**senha:** 123

---

### URL de uso no VsCode: 
**http://127.0.0.1:8000** 

Para carregar o banco de dados em seu projeto:  python manage.py makemigrations Farmacia.
Caso queira atualizar algo no banco:
**as vezes so o comando "python manage.py migrate" já é suficiente, em caso de erro realize o passo a passo**
-Delete a pasta migrations dentro do seu app farmacia.
-Delete o arquivo db.sqlite3 na raiz do projeto para começar com um banco de dados limpo.
-Execute o comando "python manage.py makemigrations Farmacia".
-Depois "python manage.py migrate" 
