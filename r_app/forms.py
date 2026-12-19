from django import forms
from django.utils import timezone
import datetime
from django.db.models import Q

from .models import Order, Booking, Contact, Table



class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['name', 'phone', 'address','payment_method']


def _now_dt() -> datetime.datetime:
    """Возвращает текущее время с учётом настройки USE_TZ в settings.py"""
    now = timezone.now()
    return timezone.localtime(now) if timezone.is_aware(now) else now

def _combine_dt(d: datetime.date, t: datetime.time) -> datetime.datetime:
    """Объединяет дату и время с учётом настройки USE_TZ в settings.py"""
    dt = datetime.datetime.combine(d, t)
    return timezone.make_aware(dt) if timezone.is_aware(timezone.now()) else dt


class BookingForm(forms.ModelForm):
    table_id = forms.IntegerField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Booking
        fields = ['branch', 'name', 'phone', 'date', 'time', 'guests']

    def clean(self):
        cleaned_data = super().clean()
        branch = cleaned_data.get('branch')
        b_date = cleaned_data.get('date')
        b_time = cleaned_data.get('time')
        guests = cleaned_data.get('guests')
        table_id = cleaned_data.get('table_id')

        if not (branch and b_date and b_time and guests):
            return cleaned_data

        now = _now_dt()
        booking_dt = _combine_dt(b_date, b_time)
        if booking_dt < now:
            raise forms.ValidationError("Нельзя забронировать столик на прошедшее время")

        # Проверка режима работы филиала
        if not branch.is_24_7:
            if branch.start_time <= branch.end_time:
                if not (branch.start_time <= b_time < branch.end_time):
                    raise forms.ValidationError(
                        f"Филиал принимает бронь с {branch.start_time.strftime('%H:%M')} до {branch.end_time.strftime('%H:%M')}"
                    )
            else:
                if branch.end_time <= b_time < branch.start_time:
                    raise forms.ValidationError(
                        f"Филиал принимает бронь с {branch.start_time.strftime('%H:%M')} до {branch.end_time.strftime('%H:%M')}"
                    )

        available_qs = self.get_available_tables(branch, booking_dt, guests)

        # Если пользователь кликнул конкретный столик на 3D-карте — проверяем именно его
        if table_id:
            if not available_qs.filter(id=table_id).exists():
                raise forms.ValidationError(
                    "Выбранный столик недоступен на это время или не вмещает столько гостей."
                )
        elif not available_qs.exists():
            raise forms.ValidationError(
                "К сожалению, на выбранное время нет свободных столиков на такое количество гостей."
            )

        return cleaned_data

    @staticmethod
    def get_busy_table_ids(branch, booking_dt: datetime.datetime) -> set:
        """Возвращает множество ID столиков, занятых в 2-часовом окне вокруг booking_dt."""
        window_start = booking_dt - datetime.timedelta(hours=2)
        window_end = booking_dt + datetime.timedelta(hours=2)

        dates_to_check = {window_start.date(), booking_dt.date(), window_end.date()}
        potential_bookings = Booking.objects.filter(
            branch=branch,
            date__in=dates_to_check,
            table_number__isnull=False
        ).values_list('table_number_id', 'date', 'time')

        busy_ids = set()
        for table_id, existing_date, existing_time in potential_bookings:
            existing_dt = _combine_dt(existing_date, existing_time)
            if window_start < existing_dt < window_end:
                busy_ids.add(table_id)
        return busy_ids

    @classmethod
    def get_available_tables(cls, branch, booking_dt: datetime.datetime, guests: int):
        busy_ids = cls.get_busy_table_ids(branch, booking_dt)
        return (
            Table.objects.filter(branch=branch, is_active=True, capacity__gte=guests)
            .exclude(id__in=busy_ids)
            .order_by('capacity', 'table_number')
        )

    @classmethod
    def get_tables_for_3d(cls, branch, booking_dt: datetime.datetime) -> list:
        """Формирует список всех столиков филиала со статусом занятости для 3D-сцены."""
        if not branch:
            return []
        busy_ids = cls.get_busy_table_ids(branch, booking_dt)
        zone_map = {'lounge': 'hall', 'terr': 'terrace'}

        tables = Table.objects.filter(branch=branch, is_active=True).order_by('table_number')
        return [
            {
                'id': t.id,
                'table_number': t.table_number,
                'zone': zone_map.get(t.zone, 'hall'),
                'zone_label': t.get_zone_display(),
                'capacity': t.capacity,
                'occupied': t.id in busy_ids,
            }
            for t in tables
        ]


class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = ['name','phone','message']


