import datetime
import json
from django.db import transaction
from django.utils.html import escape
from django.views.decorators.http import require_POST
from django.http import JsonResponse

from django.shortcuts import render, redirect

from .models import Category, Menu, Staff, Branch, Cart, Order, OrderItem
from .forms import OrderForm, ContactForm, BookingForm, _now_dt, _combine_dt
from django.contrib import messages
from django.conf import settings
from .utils import send_msg


def _get_delivery_price() -> int:
    """Возвращает стоимость доставки из settings.py или значение по умолчанию"""
    return getattr(settings, 'DELIVERY_PRICE', 20000)


def _ensure_session(request) -> str:
    """Гарантирует наличие session_key и возвращает его"""
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def _get_cart_summary(session_key: str) -> dict:
    """Формирует сводку по корзине для AJAX-ответов"""
    delivery = _get_delivery_price()
    items = Cart.objects.filter(session_key=session_key).select_related('dish')
    abs_total = sum(x.total_price for x in items)
    cart_count = sum(x.quantity for x in items)
    total_with_delivery = abs_total + delivery if items.exists() else 0

    return {
        'cart_count': cart_count,
        'abs_total': f"{abs_total:,}",
        'with_delivery': f"{total_with_delivery:,}",
        'is_empty': not items.exists()
    }



def index(request):
    ctx={}
    return render(request,'index.html',ctx)



def menu(request):
    categories = Category.objects.filter(is_menu=True,is_active=True)
    meals = Menu.objects.filter(is_active=True).select_related('category')

    ctx = {
        "categories": categories,
        "meals":meals,
    }
    return render(request,'menu.html',ctx)



def branch(request):
    branches = Branch.objects.all()
    ctx = {
        "branches":branches,
    }
    return render(request,'branch.html',ctx)



def about(request):
    ctx = {}
    return render(request,'about.html',ctx)



def contacts(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            contact = form.save()

            tg_message = (
                f"📩 <b>Новое обращение — GreenSea</b>\n\n"
                f"👤 <b>Имя:</b> {escape(contact.name)}\n"
                f"📞 <b>Телефон:</b> {escape(contact.phone)}\n"
                f"💬 <b>Сообщение:</b> {escape(contact.message)}"
            )
            send_msg(tg_message)

            messages.success(request, "Спасибо за обращение! Мы получили ваше сообщение и скоро свяжемся с вами.")
            return redirect('contacts')
    else:
        form = ContactForm()

    ctx = {
        "form": form,
    }
    return render(request, 'contacts.html', ctx)



def staff(request):
    employee = Staff.objects.select_related('branch').defer('salary').all()

    ctx = {
        "employee": employee,
    }
    return render(request,'staff.html',ctx)



def booking(request):
    branches = Branch.objects.all()

    branch_param = request.GET.get('branch')
    selected_branch_id = int(branch_param) if branch_param and branch_param.isdigit() else None
    if not selected_branch_id and branches.exists():
        selected_branch_id = branches.first().id

    # Дефолтные дата и время (например, сегодня + 1 час, округлённый до минут)
    now_local = _now_dt()
    default_dt = now_local + datetime.timedelta(hours=1)
    default_date = default_dt.strftime('%Y-%m-%d')
    default_time = default_dt.strftime('%H:%M')

    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            b_branch = form.cleaned_data['branch']
            b_date = form.cleaned_data['date']
            b_time = form.cleaned_data['time']
            guests = form.cleaned_data['guests']
            requested_table_id = form.cleaned_data.get('table_id')
            booking_dt = _combine_dt(b_date,b_time)

            # Блокируем подбор столика транзакцией, чтобы два гостя не заняли один стол одновременно
            with transaction.atomic():
                available_qs = BookingForm.get_available_tables(b_branch, booking_dt, guests).select_for_update()
                if requested_table_id:
                    available_table = available_qs.filter(id=requested_table_id).first()
                else:
                    available_table = available_qs.first()

                if not available_table:
                    form.add_error(None, "Пока вы заполняли форму, этот столик уже заняли. Выберите другой.")
                else:
                    booking_obj = form.save(commit=False)
                    booking_obj.table_number = available_table
                    booking_obj.save()

                    branch_name = b_branch.name if b_branch else "Не указан"

                    tg_message = (
                        f"🍽 <b>Новая бронь столика #{booking_obj.id} — GreenSea</b>\n\n"
                        f"🏠 <b>Филиал:</b> {escape(branch_name)}\n"
                        f"🪑 <b>Зона:</b> {escape(booking_obj.table_number.get_zone_display())}\n"
                        f"🔢 <b>Номер столика:</b> {booking_obj.table_number.table_number}\n"
                        f"👤 <b>Гость:</b> {escape(booking_obj.name)}\n"
                        f"📞 <b>Телефон:</b> {escape(booking_obj.phone)}\n"
                        f"📅 <b>Дата и время:</b> {booking_obj.date} в {booking_obj.time}\n"
                        f"👥 <b>Гостей:</b> {booking_obj.guests}"
                    )
                    send_msg(tg_message)

                    messages.success(
                        request,
                        f"Столик №{available_table.table_number} в филиале «{branch_name}» забронирован на {booking_obj.date} в {booking_obj.time}"
                    )
                    return redirect(f"/booking/?branch={b_branch.id}")
    else:
        form = BookingForm()

    # Формируем начальный JSON для 3D-зала при загрузке страницы
    active_branch = branches.filter(id=selected_branch_id).first() if selected_branch_id else None
    initial_tables = BookingForm.get_tables_for_3d(active_branch, default_dt)

    ctx = {
        "branches": branches,
        "selected_branch_id": selected_branch_id,
        "default_date": default_date,
        "default_time": default_time,
        "initial_tables_json": json.dumps(initial_tables, ensure_ascii=False),
        "form": form,
    }
    return render(request,'booking.html',ctx)



def booking_availability(request):
    """AJAX-эндпоинт для живого обновления занятости столиков на 3D-карте."""
    branch_id = request.GET.get('branch')
    date_str = request.GET.get('date')
    time_str = request.GET.get('time')

    branch = Branch.objects.filter(id=branch_id).first() if branch_id and branch_id.isdigit() else None
    if not branch or not date_str or not time_str:
        return JsonResponse({'ok': False, 'error': 'Неверные параметры'}, status=400)

    try:
        b_date = datetime.date.fromisoformat(date_str)
        b_time = datetime.time.fromisoformat(time_str)
        # Используем ту же функцию _combine_dt, что и в основной view booking,
        # чтобы не было расхождения часовых поясов для сегодняшней даты
        booking_dt = _combine_dt(b_date, b_time)
    except ValueError:
        return JsonResponse({'ok': False, 'error': 'Некорректный формат даты или времени'}, status=400)

    tables_data = BookingForm.get_tables_for_3d(branch, booking_dt)
    return JsonResponse({
        'ok': True,
        'tables': tables_data,
    })


def cart(request):
    session_key = _ensure_session(request)
    delivery = _get_delivery_price()

    dishes = Cart.objects.filter(session_key=session_key).select_related('dish').order_by('-id')
    abs_total = sum([x.total_price for x in dishes])
    total_with_delivery = abs_total + delivery if dishes else 0

    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid() and dishes.exists():
            with transaction.atomic():
                order = form.save(commit=False)
                order.total_price = total_with_delivery
                order.save()

                # Формируем список блюд для Telegram
                items_lines = []
                for item in dishes:
                    OrderItem.objects.create(
                        order=order,
                        dish=item.dish,
                        dish_name = item.dish.name,
                        quantity=item.quantity,
                        price=item.dish.get_int_price()
                    )
                    items_lines.append(f"• {escape(item.dish.name)} × {item.quantity} = {item.total_price:,} сум")
                dishes.delete()

            # Текст уведомления в Telegram
            items_text = "\n" + "\n".join(items_lines)
            tg_message = (
                f"🌱 <b>Новый заказ #{order.id} — GreenSea</b>\n\n"
                f"👤 <b>Клиент:</b> {escape(order.name)}\n"
                f"📞 <b>Телефон:</b> {escape(order.phone)}\n"
                f"📍 <b>Адрес:</b> {escape(order.address)}\n"
                f"🛒 <b>Состав заказа:</b>{items_text}\n\n"
                f"🚚 <b>Доставка:</b> {delivery:,} сум\n"
                f"💰 <b>Итого:</b> {order.total_price:,} сум\n"
                f"💳 <b>Способ оплаты:</b> {order.get_payment_method_display()}"
            )
            send_msg(tg_message)
            messages.success(request, f"Ваш заказ #{order.id} успешно оформлен! Администратор скоро свяжется с вами.")
            return redirect('cart')

    else:
        form = OrderForm()

    ctx={
        "dishes":dishes,
        "abs_total_price": f"{abs_total:,}",
        "with_delivery":f"{total_with_delivery:,}",
        "delivery": f"{delivery:,}",
        "form": form,
    }

    return render(request,'cart.html',ctx)


@require_POST
def add_cart(request,dish_id):
    session_key = _ensure_session(request)

    dish = Menu.objects.filter(id=dish_id,is_active=True).first()
    if not dish:
        return JsonResponse({
                'ok': False,
                'error': 'Блюдо не найдено'}, status=404)

    cart_item, created = Cart.objects.get_or_create(dish=dish,session_key=session_key)
    if not created:
        cart_item.quantity += 1
        cart_item.save()

    summary = _get_cart_summary(session_key)
    return JsonResponse({
        'ok': True,
        'quantity': cart_item.quantity,
        'cart_count': summary['cart_count'],
    })



@require_POST
def cart_plus(request, cart_id):
    session_key = _ensure_session(request)

    item = Cart.objects.filter(id=cart_id,session_key=session_key).first()
    if not item:
        return JsonResponse({
            'ok': False,
            'error': 'Позиция не найдена'}, status=404)

    item.quantity += 1
    item.save()

    summary = _get_cart_summary(session_key)
    return JsonResponse({
        'ok': True,
        'add': True,
        'quantity': item.quantity,
        'item_total': f"{item.total_price:,}",
        **summary
    })



@require_POST
def cart_minus(request, cart_id):
    session_key = _ensure_session(request)

    item = Cart.objects.filter(id=cart_id,session_key=session_key).first()
    if not item:
        return JsonResponse({
            'ok': False,
            'error': 'Позиция не найдена'
        },status=404)

    if item.quantity > 1:
        item.quantity -= 1
        item.save()
        removed = False
        quantity = item.quantity
        item_total = f"{item.total_price:,}"
    else:
        item.delete()
        removed = True
        quantity = 0
        item_total = '0'

    summary = _get_cart_summary(session_key)
    return JsonResponse({
        'ok': True,
        'removed': removed,
        'quantity': quantity,
        'item_total': item_total,
        **summary
    })



@require_POST
def cart_remove(request, cart_id):
    session_key = _ensure_session(request)

    item = Cart.objects.filter(id=cart_id,session_key=session_key).first()
    if not item:
        return JsonResponse({
            'ok': False,
            'error': 'Позиция не найдена'
        },status=404)

    item.delete()

    summary = _get_cart_summary(session_key)
    return JsonResponse({
        'ok': True,
        'removed': True,
        'quantity': 0,
        'item_total': '0',
        **summary
    })


