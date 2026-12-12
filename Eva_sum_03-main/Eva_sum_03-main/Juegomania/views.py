from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import render, get_object_or_404, redirect

from .forms import PedidoForm
from .models import Juego, Categoria, Pedido
from .services import crear_pedido


def formatear_clp(valor):
    """Formatea un número entero a pesos chilenos (ej: $45.000 CLP)."""
    return f"${valor:,.0f} CLP".replace(',', '.')


def catalogo_view(request):
    """Permite combinar búsqueda por nombre y filtro por categoría."""
    query = request.GET.get('q', '').strip()
    cat_id = request.GET.get('categoria', '').strip()

    categorias = Categoria.objects.all()
    juegos = Juego.objects.filter(disponible=True).select_related('categoria')
    if query:
        juegos = juegos.filter(nombre__icontains=query)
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


def detalle_juego_view(request, juego_id):
    """Muestra el detalle solo si está disponible, de lo contrario lanza 404."""
    juego = get_object_or_404(Juego, id=juego_id, disponible=True)
    juego.precio_clp = formatear_clp(juego.precio)
    formulario = PedidoForm(request.POST if request.method == 'POST' else None, stock=juego.stock)
    error_mensaje = None
    estado_http = 200

    if request.method == 'POST':
        if juego.stock <= 0:
            error_mensaje = "Este juego está agotado y no permite realizar pedidos."
        elif formulario.is_valid():
            try:
                pedido = crear_pedido(juego_id=juego.pk, **formulario.cleaned_data)
            except ValidationError as error:
                error_mensaje = error.messages[0]
                juego = get_object_or_404(Juego, pk=juego_id, disponible=True)
                juego.precio_clp = formatear_clp(juego.precio)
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


def comprobante_view(request):
    pedido_id = request.session.get('ultimo_pedido_id')
    if not pedido_id:
        return redirect('catalogo')
    
    pedido = get_object_or_404(Pedido, id=pedido_id)
    total = pedido.juego.precio * pedido.cantidad
    total_clp = formatear_clp(total)

    context = {
        'pedido': pedido,
        'total_clp': total_clp,
    }
    return render(request, 'Juegomania/comprobante.html', context)
