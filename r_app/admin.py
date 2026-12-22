from django.contrib import admin
from .models import Category, Menu, Branch, Staff, Booking, Order, Cart, OrderItem, Contact, Table, SiteSettings
from django.utils.html import format_html
from django.urls import reverse


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    fields = ['dish', 'dish_name', 'quantity', 'price']
    readonly_fields = ['dish_name', 'price']
    extra = 0



@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id','name','slug','is_active','is_menu','food_cnt']
    list_display_links = ['name','id']
    list_filter = ('is_menu', 'is_active')
    list_per_page = 3
    ordering = ['id']
    actions = ['make_active', 'make_inactive']


    @admin.display(description="Number of dishes", empty_value="--")
    def food_cnt(self, obj):
        url = f"{reverse('admin:r_app_menu_changelist')}?category__id__exact={obj.id}"
        cnt = obj.foods.count()
        return format_html("<a href='{}'>{}</a>", url, cnt)

    @admin.action(description="Category active")
    def make_active(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="Category inactive")
    def make_inactive(self, request, queryset):
        queryset.update(is_active=False)



@admin.register(Menu)
class MenuAdmin(admin.ModelAdmin):
    list_display = ['id','name','show_info','category','show_new_price','is_active','show_img']
    list_display_links = ['id','name']
    list_filter = ['category','is_active']
    list_per_page = 4
    ordering = ('id',)
    actions = ['make_act','make_inact']

    @admin.display(empty_value="--")
    def show_img(self,obj):
        if obj.image:
            html = "<img src='{}' width='60px' height='60px' style='border-radius: 15%; object-fit: cover;'>"
            return format_html(html,obj.image.url)

    @admin.display(description="Price",empty_value="--", ordering='price')
    def show_new_price(self,obj):
        if obj.discount:
            html = "<del style='color: red;'>{} UZS</del><br>" \
            "<span style='color: green;'>{} UZS</span>"
            return format_html(html,f"{obj.price:,}",obj.get_price())
        return f"{obj.get_price()} UZS"

    @admin.display(description="Info", empty_value="--", ordering='info')
    def show_info(self, obj):
        info = ' '.join(obj.info.split()[:5])
        url = reverse('admin:r_app_menu_change', args=[obj.id])
        return format_html("{} <a href='{}' title='{}'>....</a>", info, url, obj.info)

    @admin.action(description="Activate")
    def make_act(self,request,queryset):
        queryset.update(is_active=True)

    @admin.action(description="Deactivate")
    def make_inact(self,request,queryset):
        queryset.update(is_active=False)



@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ['id','f_name','get_position_display','info','exp','salary','branch','show_image']
    list_display_links = ['id','f_name']
    list_filter = ['position','branch']
    search_fields = ['f_name','info']
    list_per_page = 5
    ordering = ['id']
    readonly_fields = ['id']

    fieldsets = [
        (
            "General", {
                "fields": ("id","f_name","position","branch")
                       }
        ),
        (
            "Extra", {
                "fields": ("exp","salary","info","image")
                     }
        ),
    ]

    @admin.display(description="Photo",empty_value="No photo")
    def show_image(self,obj):
        if obj.image:
            html = "<img src='{}' width='60px' height='60px' style='border-radius: 50%; object-fit: cover;'>"
            return format_html(html,obj.image.url)
        return "-"



@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ['id','name','address','get_time','is_24_7','get_phone']
    list_display_links = ['id','name']
    list_filter = ['is_24_7','name']
    ordering = ['id']
    list_per_page = 5



@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id','dish','quantity','total_price']
    list_display_links = ['id', 'dish']
    list_per_page = 5



@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['id','branch','name','phone','date','time','guests','created_at','table_number']



@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id','name','phone','address','total_price','status','created_at','payment_method','payment_status']
    list_display_links = ['id','name']
    search_fields = ['id','phone','name']
    list_filter = ['payment_method','payment_status']
    inlines = [OrderItemInline]
    list_editable = ['status','payment_status']
    readonly_fields = ['id','created_at','total_price']



@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ['id','name','phone','message','created_at','is_contacted']
    list_display_links = ['id', 'name']
    list_filter = ['is_contacted']
    list_editable = ['is_contacted']
    readonly_fields = ['id','created_at']


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ['id', 'branch','table_number','get_zone_display','capacity','is_active']
    list_display_links = ['id','table_number']
    list_filter = ['branch', 'zone', 'is_active']


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ['delivery_price', 'updated_at']
    fields = ['delivery_price']

    def has_add_permission(self, request):
        # Запрещаем создавать вторую запись, если одна уже существует
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        # Запрещаем случайно удалить настройки
        return False
