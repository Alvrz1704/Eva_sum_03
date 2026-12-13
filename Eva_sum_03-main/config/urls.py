from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from django.views import defaults


def handler404(request, exception):
    if request.path_info.startswith("/api/"):
        return JsonResponse({"detail": "Recurso no encontrado."}, status=404)
    return defaults.page_not_found(request, exception)


def handler500(request):
    if request.path_info.startswith("/api/"):
        return JsonResponse({"detail": "Error interno del servidor."}, status=500)
    return defaults.server_error(request)


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('Juegomania.api.urls')),
    path('', include('Juegomania.urls')),
]

# Esto permite que Django muestre las imágenes subidas en el admin
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
