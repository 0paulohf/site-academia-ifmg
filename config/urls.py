
from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import path, include
from academia.views import LoginPorPerfilView
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path(
        '',
        LoginPorPerfilView.as_view(redirect_authenticated_user=True),
        name='login'
    ),
    path(
        'logout/',
        LogoutView.as_view(next_page='login'),
        name='logout'
    ),
    path('admin/', admin.site.urls),
    path('academia/', include('academia.urls')),
]

# Serve os vídeos da pasta media durante o desenvolvimento local.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)