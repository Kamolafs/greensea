from r_app.models import Cart
from django.db.models import Sum


def site_context(request):
    current_url = request.resolver_match.url_name if request.resolver_match else ""

    raw_menus = [
        {"menu": "Главная", "url_name": "home"},
        {"menu": "Меню", "url_name": "menu"},
        {"menu": "Филиалы", "url_name": "branch"},
        {"menu": "О нас", "url_name": "about"},
        {"menu": "Контакты", "url_name": "contacts"},
        {"menu": "Команда", "url_name": "staff"},
    ]

    menus = []
    for item in raw_menus:
        is_active = item["url_name"] == current_url
        menus.append({
            "menu": item["menu"],
            "url_name": item["url_name"],
            "class": (
                "bg-eco-mintLight text-eco-green font-bold px-3.5 py-1.5 rounded-full"
                if is_active
                else "hover:text-eco-green transition"
            ),
        })
    c_count = 0
    if request.session.session_key:
        c_count = Cart.objects.filter(session_key=request.session.session_key).aggregate(total=Sum('quantity'))['total'] or 0

    return {
        "pages": menus,
        "c_count": c_count,
    }