from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.staticfiles.urls import staticfiles_urlpatterns

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('apps.accounts.urls', namespace='accounts')),
    path('pacientes/', include('apps.pacientes.urls', namespace='pacientes')),
    path('vacunacion/', include('apps.vacunacion.urls', namespace='vacunacion')),
    path('reportes/', include('apps.reportes.urls', namespace='reportes')),
    path('auditoria/', include('apps.auditoria.urls', namespace='auditoria')),
    path('', include('apps.core.urls', namespace='core')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += staticfiles_urlpatterns()

