"""
Alta de la sub-marca Pura Pasión («para el hincha»): chops, figuras, copas y
réplicas de trofeos impresos en 3D.

Se crea como migración de datos (y no a mano desde el admin) para que exista
igual en local, en el entorno de prueba y en producción sin replicar nada a
mano. Nace OCULTA (`show_in_navbar=False`): se entra solo por
3darg.com/purapasion y no se indexa en Google hasta cargar productos (mismo
mecanismo que MiniSlam). Para publicarla: prender "Show in navbar" en el admin.

- Paleta y tipografías: Design System «Pura Pasión — Branding y web» (dic 2026).
- Envío gratis, descuento por transferencia y descuentos por cantidad: copiados
  de Lumy al momento de crearla (pedido del dueño: «lo hago de la misma forma»).
- Redes: claves vacías en `social_links`, listas para completar en el admin.

Idempotente: si la marca ya existe (ej. alguien la creó a mano) no la toca.
También crea sus 5 categorías (Hinchas, Deportistas, Copas y premiaciones,
Réplicas de trofeos, Navidad), vacías, para que el dueño cargue productos.

Reversible: el rollback la borra (con sus categorías) solo si no tiene
productos, pedidos ni carritos.
"""

from django.db import migrations

SLUG = "purapasion"

# Valores de Lumy al 2026-12-08, por si Lumy no existe en esta base.
LUMY_DEFAULTS = {
    "shipping_config": {
        "free_shipping_threshold_sucursal": 100000,
        "free_shipping_threshold_domicilio": 120000,
    },
    "transfer_discount_percent": 10,
    "cart_discount_config": [
        {"min_quantity": 5, "discount_percent": 5},
        {"min_quantity": 10, "discount_percent": 7},
        {"min_quantity": 20, "discount_percent": 10},
    ],
}

# Mismos valores en claro y oscuro: la marca es siempre «noche de partido»,
# no depende del modo del sistema del visitante.
_PALETA = {
    "--background": "#0C1427",          # Noche
    "--foreground": "#FFFFFF",          # Blanco
    "--card": "#16213A",                # Tribuna
    "--card-foreground": "#FFFFFF",
    "--popover": "#16213A",
    "--popover-foreground": "#FFFFFF",
    "--primary": "#2AA53D",             # Cancha
    "--primary-foreground": "#0C1427",
    "--secondary": "#16213A",
    "--secondary-foreground": "#FFFFFF",
    "--muted": "#16213A",
    "--muted-foreground": "#9AA6BC",    # Acero
    "--accent": "#16213A",
    "--accent-foreground": "#FFFFFF",
    "--border": "#24314F",
    "--input": "#24314F",
    "--ring": "#2AA53D",
    "--destructive": "#E5484D",
}
THEME = {"light": dict(_PALETA), "dark": dict(_PALETA)}

PAGE_CONFIG = {
    "announcement": "SET NAVIDEÑO HINCHA · EDICIÓN LIMITADA · YA PODÉS ENCARGARLO",
    "hero_eyebrow": "HINCHAS · DEPORTISTAS · CAMPEONES",
    "hero_title": "LA PASIÓN, HECHA OBJETO",
    "hero_subtitle": (
        "Chops, figuras, copas y réplicas de trofeos impresos en 3D con los "
        "colores de tu club. Para la vitrina, la mesa del asado o el podio del torneo."
    ),
    "production_time": "48 a 72 hs",
    "steps": [
        {"title": "Elegís o nos contás tu idea", "desc": "Un producto del catálogo o algo a medida: tu club, tu torneo, tu nombre."},
        {"title": "Lo diseñamos e imprimimos en 3D", "desc": "Con los colores exactos que querés. Demora estimada: 48 a 72 hs."},
        {"title": "Te llega a tu casa", "desc": "Envíos a todo el país por Correo Argentino, a sucursal o a domicilio. Pagás con Mercado Pago o transferencia."},
    ],
    "newsletter_title": "SUMATE A LA HINCHADA",
    "newsletter_subtitle": "Lanzamientos, ediciones limitadas y novedades antes que nadie.",
}

SOCIAL_LINKS = {"instagram": "", "tiktok": "", "whatsapp": ""}

# Los cuatro "mundos" de la maqueta + la colección de Navidad. Slugs con
# prefijo porque Category.slug es único en todo el sistema (todas las marcas).
CATEGORIAS = [
    ("Hinchas", "purapasion-hinchas", "HIN"),
    ("Deportistas", "purapasion-deportistas", "DEP"),
    ("Copas y premiaciones", "purapasion-copas-y-premiaciones", "COP"),
    ("Réplicas de trofeos", "purapasion-replicas", "REP"),
    ("Navidad", "purapasion-navidad", "NAV"),
]


def crear(apps, schema_editor):
    Brand = apps.get_model("brands", "Brand")
    Category = apps.get_model("products", "Category")
    if Brand.objects.filter(slug=SLUG).exists():
        return

    parent = Brand.objects.filter(slug="3darg").first()
    lumy = Brand.objects.filter(slug="lumy").first()
    comercial = (
        {
            "shipping_config": dict(lumy.shipping_config or {}),
            "transfer_discount_percent": lumy.transfer_discount_percent,
            "cart_discount_config": list(lumy.cart_discount_config or []),
        }
        if lumy
        else LUMY_DEFAULTS
    )

    Brand.objects.create(
        name="Pura Pasión",
        slug=SLUG,
        parent=parent,
        sku_prefix="PPA",
        brand_type="ecommerce",
        is_active=True,
        show_in_navbar=False,
        navbar_order=5,
        slogan="Para el hincha",
        short_description=(
            "Chops, figuras, copas y réplicas de trofeos impresos en 3D con los colores de tu club."
        ),
        description=(
            "Pura Pasión hace objetos para hinchas, deportistas y campeones: chops, "
            "figuras, copas y réplicas de trofeos impresos en 3D. Una bandera que "
            "flamea y se funde con la pelota: el gesto del hincha que alienta en cada partido."
        ),
        theme=THEME,
        social_links=SOCIAL_LINKS,
        page_config=PAGE_CONFIG,
        **comercial,
    )
    marca = Brand.objects.get(slug=SLUG)
    for nombre, slug, prefijo in CATEGORIAS:
        if not Category.objects.filter(slug=slug).exists():
            Category.objects.create(name=nombre, slug=slug, brand=marca, sku_prefix=prefijo)


def borrar(apps, schema_editor):
    Brand = apps.get_model("brands", "Brand")
    Product = apps.get_model("products", "Product")
    Order = apps.get_model("orders", "Order")
    Cart = apps.get_model("cart", "Cart")
    marca = Brand.objects.filter(slug=SLUG).first()
    if marca is None:
        return
    en_uso = (
        Product.objects.filter(brand=marca).exists()
        or Order.objects.filter(brand=marca).exists()
        or Cart.objects.filter(brand=marca).exists()
    )
    if en_uso:
        # Ya tiene datos reales: no se borra en un rollback.
        return
    marca.categories.all().delete()
    marca.delete()


class Migration(migrations.Migration):

    dependencies = [
        ("brands", "0010_transfer_discount_help_text"),
        ("products", "0043_stock_puede_ser_negativo"),
        ("orders", "0012_order_presupuestos3d_sync_error"),
        ("cart", "0005_talles_variantes_fase2"),
    ]

    operations = [
        migrations.RunPython(crear, borrar),
    ]
