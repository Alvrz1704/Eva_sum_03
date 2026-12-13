import re

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, redirect_to_login
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import render, get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods, require_safe

from .formatos import formatear_clp
from .forms import InicioSesionForm, PedidoForm, RegistroForm
from .models import Juego, Categoria, Pedido
from .services import crear_pedido, identificador_valido


class InicioSesionView(LoginView):
    template_name = "Juegomania/login.html"
    authentication_form = InicioSesionForm
    redirect_authenticated_user = True

    def get_redirect_url(self):
        destino = super().get_redirect_url()
        return "" if destino == self.request.path else destino

    def form_valid(self, form):
        # La sesión anónima puede conservar un comprobante previo al inicio de sesión.
        self.request.session.pop("ultimo_pedido_id", None)
        return super().form_valid(form)


@sensitive_post_parameters("password1", "password2")
@require_http_methods(["GET", "POST"])
def registro_view(request):
    if request.user.is_authenticated:
        return redirect("catalogo")

    destino = request.POST.get("next", request.GET.get("next", ""))
    if not url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        destino = ""

    formulario = RegistroForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and formulario.is_valid():
        try:
            with transaction.atomic():
                usuario = formulario.save()
        except IntegrityError:
            # Otra solicitud pudo registrar el correo o el usuario después de validar.
            formulario = RegistroForm(request.POST)
            if formulario.is_valid() or not {"username", "email"}.intersection(formulario.errors):
                raise
        else:
            request.session.pop("ultimo_pedido_id", None)
            login(request, usuario)
            messages.success(request, "Tu cuenta se creó correctamente. Ya iniciaste sesión.")
            return HttpResponseRedirect(destino) if destino else redirect("catalogo")

    return render(request, "Juegomania/registro.html", {"form": formulario, "next": destino})


def catalogo_view(request):
    """Permite combinar búsqueda por nombre y filtro por categoría."""
    query = request.GET.get('q', '').strip()
    cat_id = request.GET.get('categoria', '').strip()

    categorias = Categoria.objects.all()
    juegos = Juego.objects.filter(disponible=True).select_related('categoria')
    if query:
        # Misma búsqueda literal que en la API, incluidas las mayúsculas acentuadas.
        juegos = juegos.filter(nombre__iregex=re.escape(query))
    if cat_id:
        # Solo los identificadores del selector pueden llegar al filtro de la base.
        if any(str(categoria.pk) == cat_id for categoria in categorias):
            juegos = juegos.filter(categoria_id=cat_id)
        else:
            juegos = juegos.none()

    for juego in juegos:
        juego.precio_clp = formatear_clp(juego.precio)

    context = {
        'juegos': juegos,
        'categorias': categorias,
        'q': query,
        'cat_id': cat_id,
    }
    return render(request, 'Juegomania/catalogo.html', context)


@require_http_methods(["GET", "HEAD", "POST"])
def detalle_juego_view(request, juego_id):
    """El detalle es público. Solo una cuenta autenticada puede comprar."""
    if request.method == "POST" and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())
    if not identificador_valido(juego_id):
        raise Http404

    juego = get_object_or_404(Juego, id=juego_id, disponible=True)
    juego.precio_clp = formatear_clp(juego.precio)
    formulario = PedidoForm(request.POST if request.method == 'POST' else None, stock=juego.stock)
    error_mensaje = None
    estado_http = 200

    if request.method == 'POST' and formulario.is_valid():
        try:
            pedido = crear_pedido(
                usuario=request.user, juego_id=juego.pk, **formulario.cleaned_data
            )
        except ValidationError as error:
            error_mensaje = error.messages[0]
            juego = get_object_or_404(Juego, pk=juego_id, disponible=True)
            juego.precio_clp = formatear_clp(juego.precio)
            formulario = PedidoForm(request.POST, stock=juego.stock)
        except IntegrityError:
            error_mensaje = "No se pudo guardar el pedido. Intenta de nuevo."
            estado_http = 409
        else:
            request.session['ultimo_pedido_id'] = pedido.id
            return redirect('comprobante')

    context = {
        'juego': juego,
        'formulario': formulario,
        'error_mensaje': error_mensaje,
    }
    return render(request, 'Juegomania/detalle_juego.html', context, status=estado_http)


@login_required
@require_safe
@never_cache
def mis_pedidos_view(request):
    pedidos = request.user.pedidos.select_related("juego").order_by("-fecha_pedido", "-pk")
    for pedido in pedidos:
        pedido.total_clp = formatear_clp(pedido.total)
    return render(request, "Juegomania/mis_pedidos.html", {"pedidos": pedidos})


@login_required
@require_safe
@never_cache
def comprobante_view(request, pedido_id=None):
    reciente = pedido_id is None
    if reciente:
        pedido_id = request.session.get("ultimo_pedido_id")
        if pedido_id is None:
            return redirect("catalogo")
    if not identificador_valido(pedido_id):
        raise Http404

    pedido = get_object_or_404(
        Pedido.objects.select_related("juego"), id=pedido_id, usuario=request.user
    )
    context = {
        'pedido': pedido,
        'total_clp': formatear_clp(pedido.total),
        'reciente': reciente,
    }
    return render(request, 'Juegomania/comprobante.html', context)
