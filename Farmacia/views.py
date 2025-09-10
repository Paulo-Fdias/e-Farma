from django.shortcuts import render
from django.contrib.auth.decorators import login_required

# View para a página inicial (após o logout)
def home(request):
    return render(request, 'Farmacia/home.html')
def recoverPwssd(request):
    return render(request, template_name='farmacia/password_reset')

# View para o dashboard (requer login)
@login_required
def dashboard(request):
    return render(request, 'Farmacia/dashboard.html')
