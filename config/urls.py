
from django.contrib import admin
from django.urls import path, include
from academia.views import LoginPorPerfilView


urlpatterns = [
    path(
        '',
        LoginPorPerfilView.as_view(redirect_authenticated_user=True),
        name='login'
    ),
    path('admin/', admin.site.urls),
    path('academia/', include('academia.urls')),
]
