from django.urls import path
from . import views

urlpatterns = [
    path("",views.index, name='home'),
    path("menu/",views.menu, name='menu'),
    path("branch/",views.branch,name='branch'),
    path("about/",views.about,name='about'),
    path("contacts/",views.contacts,name='contacts'),
    path("booking/",views.booking,name='booking'),
    path("booking/availability/",views.booking_availability,name='booking_availability'),
    path("staff/",views.staff,name="staff"),
    path("cart/",views.cart,name='cart'),
    path('add_cart/<int:dish_id>/', views.add_cart, name='add_cart'),

    path('cart/plus/<int:cart_id>/', views.cart_plus, name='cart_plus'),
    path('cart/minus/<int:cart_id>/',views.cart_minus,name='cart_minus'),
    path('cart/remove/<int:cart_id>/',views.cart_remove,name='cart_remove'),


]

