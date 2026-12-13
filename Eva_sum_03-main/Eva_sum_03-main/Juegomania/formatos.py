def formatear_clp(valor):
    """Muestra el monto en pesos enteros sin inventar precios históricos."""
    if valor is None:
        return "Sin precio registrado"
    return f"${valor:,} CLP".replace(",", ".")
