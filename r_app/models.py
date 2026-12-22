from django.db import models
from django.utils.text import slugify
from django.core.validators import MaxValueValidator, RegexValidator, MinValueValidator

from .utils import clean_phone, format_phone

from django.conf import settings

phone_validator = RegexValidator(
    regex=r"^\+?[\d\s\-\(\)]{9,20}$",
    message="Введите корректный номер телефона (от 9 до 15 цифр)")



class Category(models.Model):
    name = models.CharField(max_length = 56, verbose_name="Category name")
    slug = models.SlugField(max_length = 120, blank=True, unique=True,verbose_name="Slug")
    is_menu = models.BooleanField(default=True, choices=[
        (True,"In menu"),
        (False,"Not in menu"),
    ], verbose_name="Show in menu")
    is_active = models.BooleanField(default=True, choices=[
        (True, "✔️ Active"),
        (False, "✖️ Inactive"),
    ], verbose_name="Status")


    def save(self, *args, **kwargs):
        if not self.slug:
            cyrillic_to_latin = {
                'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
                'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
                'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
                'ф': 'f', 'х': 'h', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch',
                'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
                'ў': 'u', 'қ': 'q', 'ғ': 'g', 'ҳ': 'h', 'ҷ': 'j'
            }

            translit_name = ''.join(cyrillic_to_latin.get(char, char) for char in self.name.lower())
            base_slug = slugify(translit_name) or "category"
            # Гарантируем уникальность слага, чтобы избежать IntegrityError
            slug = base_slug
            counter = 1
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug

        super(Category, self).save(*args, **kwargs)


    def __str__(self):
        return f"{self.name}"


    class Meta:
        verbose_name = "4.Category"
        verbose_name_plural= "4.Categories"



class Menu(models.Model):
    name = models.CharField(max_length=56, verbose_name="Dish name")
    price = models.PositiveIntegerField(default=60000, verbose_name="Base price")
    discount = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(100)], verbose_name="Discount (0-100%)")
    info = models.TextField(verbose_name="Description")
    category = models.ForeignKey(Category,on_delete=models.CASCADE,related_name="foods", verbose_name="Category")
    image = models.ImageField(upload_to = "menu/", verbose_name="Image")
    is_active = models.BooleanField(default=True, choices=[
        (True," ✔️ In menu"),
        (False,"️✖️ Hidden"),
    ], verbose_name="Status")


    def __str__(self):
        return f"{self.name}"


    def get_int_price(self) -> int:
        new_price = int(self.price * (1 - self.discount / 100))
        return new_price


    def get_str_price(self) -> str:
        return f"{self.price:,}"


    def get_price(self) -> str:
        return f"{self.get_int_price():,}"


    class Meta:
        verbose_name = "3.Menu item"
        verbose_name_plural = "3.Menu"



class Branch(models.Model):
    name = models.CharField(max_length=56, verbose_name="Branch name")
    address = models.TextField(max_length=256, verbose_name="Address")
    start_time = models.TimeField(default="08:00:00", verbose_name="Opening time")
    end_time = models.TimeField(default="23:00:00", verbose_name="Closing time")
    is_24_7 = models.BooleanField(default=False, verbose_name="Open 24/7")
    phone = models.CharField(max_length=20, validators=[phone_validator], verbose_name="Phone")


    def get_time(self) -> str:
        if self.is_24_7:
            return "Круглосуточно 24/7"
        return f"{self.start_time.strftime('%H:%M')} - {self.end_time.strftime('%H:%M')}"


    def save(self,*args,**kwargs):
        self.phone = clean_phone(self.phone)
        return super(Branch,self).save(*args,**kwargs)


    def get_phone(self) -> str:
        return format_phone(self.phone)


    def __str__(self):
        return f"{self.name}"


    class Meta:
        verbose_name = "6.Branch"
        verbose_name_plural = "6.Branches"



class Staff(models.Model):
    f_name = models.CharField(max_length=56,verbose_name="Full name")
    POSITIONS = [
        ("chef","Шеф-повар"),
        ("sous","Су-шеф"),
        ("cook","Повар"),
        ("baris","Бариста"),
        ("mngr","Менеджер"),
        ("baker","Пекарь"),
        ("wait","Официант"),
    ]
    info = models.TextField(verbose_name="Description / Bio")
    position = models.CharField(max_length=5, choices=POSITIONS, verbose_name="Position")
    exp = models.PositiveIntegerField(default=2, verbose_name="Experience (years)")
    salary = models.PositiveIntegerField(default=4_000_000, verbose_name="Salary")
    branch = models.ForeignKey(Branch,on_delete=models.SET_NULL, null = True, blank=True, verbose_name="Branch")
    image = models.ImageField(upload_to="staff/", verbose_name="Image")


    def __str__(self):
        return f"{self.f_name} ({self.get_position_display()})"


    class Meta:
        verbose_name = "7.Staff member"
        verbose_name_plural = "7.Staff"



class Table(models.Model):
    branch = models.ForeignKey(Branch,on_delete=models.CASCADE,related_name='tables', verbose_name="Branch")
    ZONES = [
        ('lounge','Зал'),
        ('terr','Терраса'),
    ]
    zone = models.CharField(max_length=6,choices=ZONES,default='lounge', verbose_name="Zone")
    table_number = models.PositiveIntegerField(verbose_name="Table number")
    capacity = models.PositiveSmallIntegerField(verbose_name="Capacity (guests)")
    is_active = models.BooleanField(default=True, verbose_name="Is active")


    def __str__(self):
        return f"{self.branch} - {self.get_zone_display()} - (#{self.table_number})"


    class Meta:
        constraints = [models.UniqueConstraint(fields=['branch','table_number'], name='unique_branch_table_number')]
        verbose_name = "9.Table"
        verbose_name_plural = '9.Tables'



class Booking(models.Model):
    name = models.CharField(max_length=56, verbose_name="Guest's name")
    phone = models.CharField(max_length=20, validators=[phone_validator], verbose_name="Phone number")
    date = models.DateField(verbose_name="Date")
    time = models.TimeField(verbose_name="Time")
    guests = models.PositiveIntegerField(default=2, verbose_name="Number of guests",validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date of creation")
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, verbose_name="Branch", null=True, blank=True,related_name="branch_bookings")
    table_number = models.ForeignKey(Table,on_delete=models.SET_NULL,related_name='booking_table',null=True,blank=True, verbose_name="Assigned table")


    def save(self,*args,**kwargs):
        self.phone = clean_phone(self.phone)
        super(Booking,self).save(*args,**kwargs)


    def __str__(self):
        return f"{self.name} — {self.date} at {self.time} ({self.guests} guests)"


    class Meta:
        verbose_name = "2.Booking"
        verbose_name_plural = "2.Bookings"



class Order(models.Model):
    name = models.CharField(max_length=56, verbose_name="Customer name")
    phone = models.CharField(max_length=20, validators=[phone_validator],verbose_name="Phone number")
    address = models.CharField(max_length=256, verbose_name="Delivery address")
    total_price = models.PositiveIntegerField(verbose_name="Total price")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date of creation")
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('prep', 'Готовится'),
        ('ready', 'Готово'),
        ('way', 'В пути'),
        ('delivered', 'Доставлено'),
        ('canceled', 'Отменено'),
    ]
    status = models.CharField(max_length=12,choices=STATUS_CHOICES,default="new", verbose_name="Status")
    PAYMENT_METHODS = [
        ('cash', 'Наличные'),
        ('payme', 'Payme'),
        ('click', 'Click'),
    ]
    payment_method = models.CharField(max_length=10,choices=PAYMENT_METHODS, default='cash', verbose_name="Payment method")
    PAYMENT_STATUSES = [
        ('unpaid', 'Не оплачен'),
        ('paid', 'Оплачен'),
    ]
    payment_status = models.CharField(max_length=10,choices=PAYMENT_STATUSES,default='unpaid', verbose_name="Payment status")


    def save(self,*args,**kwargs):
        self.phone = clean_phone(self.phone)
        super(Order,self).save(*args,**kwargs)


    def __str__(self):
        return f"Order #{self.id} - {self.name} ({self.total_price:,} сум)"


    class Meta:
        verbose_name = "1.Order"
        verbose_name_plural = "1.Orders"



class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items", verbose_name="Order")
    dish = models.ForeignKey(Menu, on_delete=models.SET_NULL, null=True, verbose_name="Dish")
    dish_name = models.CharField(max_length=56, blank=True, verbose_name="Dish name (snapshot)")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Quantity")
    price = models.PositiveIntegerField(verbose_name="Price")

    def save(self, *args, **kwargs):
        if self.dish and not self.dish_name:
            self.dish_name = self.dish.name
        super(OrderItem, self).save(*args, **kwargs)


    def __str__(self):
        name = self.dish_name or (self.dish.name if self.dish else "Deleted dish")
        return f"{name} x {self.quantity}"


    class Meta:
        verbose_name = "Order item"
        verbose_name_plural = "Order items"



class Cart(models.Model):
    dish = models.ForeignKey(Menu, on_delete= models.CASCADE, verbose_name="Dish")
    quantity = models.PositiveSmallIntegerField(default=1, verbose_name="Quantity")
    total_price = models.PositiveIntegerField(default=0, blank=True, null=True, editable=False)
    session_key = models.CharField(max_length=40,null=True, blank=True,db_index=True)


    def save(self,*args,**kwargs):
        self.total_price = self.dish.get_int_price() * self.quantity
        return super(Cart,self).save(*args, **kwargs)


    def __str__(self):
        return f"{self.dish.name} ({self.quantity} шт)"


    def get_total_price(self) -> str:
        return f"{self.total_price:,}"


    class Meta:
        verbose_name = "5.Cart"
        verbose_name_plural = "5.Carts"



class Contact(models.Model):
    name = models.CharField(max_length=56, verbose_name="Sender name")
    phone = models.CharField(max_length=20, validators=[phone_validator], verbose_name="Phone")
    message = models.TextField(verbose_name="Message")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Sent at")
    is_contacted = models.BooleanField(default=False, verbose_name="Processed")


    def save(self,*args,**kwargs):
        self.phone = clean_phone(self.phone)
        super(Contact,self).save(*args,**kwargs)

    def __str__(self):
        return f"{self.name} ({self.phone})"

    class Meta:
        verbose_name = "8.Contact"
        verbose_name_plural = "8.Contacts"



class SiteSettings(models.Model):
    """Единственная запись настроек сайта, редактируемая через админку"""
    delivery_price = models.PositiveIntegerField(default=20000, verbose_name="Delivery cost (сум)")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Updated")

    class Meta:
        verbose_name = "Delivery settings"
        verbose_name_plural = "Delivery settings"

    def __str__(self):
        return f"Delivery cost: {self.delivery_price:,} сум".replace(',', '')

    def save(self, *args, **kwargs):
        # Жёстко фиксируем pk=1, чтобы в БД всегда была только ОДНА запись
            self.pk = 1
            super(SiteSettings, self).save(*args, **kwargs)

    @classmethod
    def get_delivery_price(cls):
        """Возвращает актуальную цену доставки из БД (или из settings/.env по умолчанию)"""
        obj, _ = cls.objects.get_or_create(
            pk=1,
            defaults={
                'delivery_price': getattr(settings, 'DELIVERY_PRICE', 20000)
                     } )
        return obj.delivery_price
