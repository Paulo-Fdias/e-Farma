from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'first_name', 'last_name', 'email', 'perfil', 'cpf')

class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = CustomUser
        # '__all__' pode ser usado no formulário de edição do admin
        fields = '__all__'