from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    CLIENT_LEVEL = 'customer'
    STAFF_LEVEL = 'staff_member'
    SUPERUSER_LEVEL = 'superuser'

    ACCESS_ROLES = [
        (CLIENT_LEVEL, 'Клиент магазина'),
        (STAFF_LEVEL, 'Сотрудник / Менеджер'),
        (SUPERUSER_LEVEL, 'Главный администратор'),
    ]

    email = models.EmailField('Электронный адрес', unique=True)
    full_name = models.CharField('Полное имя (ФИО)', max_length=255)
    access_type = models.CharField(
        'Уровень доступа', 
        max_length=20, 
        choices=ACCESS_ROLES, 
        default=CLIENT_LEVEL
    )
    
    is_active = models.BooleanField('Активен', default=True)
    is_staff = models.BooleanField('Доступ в админ-панель', default=False)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        verbose_name = 'Учетная запись'
        verbose_name_plural = 'Учетные записи'

    def __str__(self):
        return f"{self.full_name} ({self.email})"

    @property
    def has_admin_access(self):
        return self.access_type == self.SUPERUSER_LEVEL

    @property
    def has_manager_access(self):
        return self.access_type == self.STAFF_LEVEL

    @property
    def is_regular_client(self):
        return self.access_type == self.CLIENT_LEVEL



class DeliveryPoint(models.Model):
    address = models.CharField(max_length=255, unique=True)

    class Meta:
        verbose_name = 'Пункт выдачи'
        verbose_name_plural = 'Пункты выдачи'
        ordering = ['address']

    def __str__(self):
        return self.address


class Product(models.Model):
    article = models.CharField(max_length=20, unique=True, verbose_name='Артикул')
    name = models.CharField(max_length=200, verbose_name='Наименование')
    unit = models.CharField(max_length=20, default='шт.', verbose_name='Единица измерения')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена (руб.)')
    bakery = models.CharField(max_length=100, verbose_name='Кондитерская / Бренд')
    cake_type = models.CharField(max_length=50, verbose_name='Тип торта')
    category = models.CharField(max_length=50, verbose_name='Категория')
    discount = models.PositiveSmallIntegerField(default=0, verbose_name='Скидка (%)')
    stock = models.PositiveIntegerField(default=0, verbose_name='Кол-во на складе')
    description = models.TextField(blank=True, verbose_name='Описание')
    photo = models.ImageField(upload_to='products/', blank=True, null=True, verbose_name='Картинка')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def discounted_price(self):
        if self.discount:
            return self.price * (100 - self.discount) / 100
        return self.price


from django.db import models
from django.db.models import Sum, F

class Order(models.Model):
    class Status(models.TextChoices):
        NEW = 'Новый', 'Новый'
        IN_PROGRESS = 'В обработке', 'В обработке'
        READY = 'Готов к выдаче', 'Готов к выдаче'
        COMPLETED = 'Завершен', 'Завершен'
        CANCELLED = 'Отменен', 'Отменен'

    STATUS_NEW = Status.NEW
    STATUS_IN_PROGRESS = Status.IN_PROGRESS
    STATUS_READY = Status.READY
    STATUS_COMPLETED = Status.COMPLETED
    STATUS_CANCELLED = Status.CANCELLED
    
    STATUS_CHOICES = Status.choices

    number = models.PositiveIntegerField('№ Заказа', unique=True)
    customer = models.ForeignKey(
        User, on_delete=models.SET_NULL, 
        null=True, blank=True,
        related_name='orders', verbose_name='Покупатель'
    )
    customer_name = models.CharField('Имя заказчика', max_length=255)
    order_date = models.DateField('Дата оформления')
    delivery_date = models.DateField('Дата поставки')
    delivery_point = models.ForeignKey(
        DeliveryPoint, on_delete=models.PROTECT,
        verbose_name='Точка самовывоза'
    )
    receipt_code = models.PositiveIntegerField('Секретный код')
    status = models.CharField(
        'Текущее состояние',
        max_length=30, 
        choices=Status.choices, 
        default=Status.NEW
    )

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-order_date', '-number']

    def __str__(self):
        return f'Заявка #{self.number}'

    @property
    def total_price(self):
        return self.items.aggregate(
            total=Sum(F('quantity') * F('product__price')) 
        )['total'] or 0



class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='Товар')
    quantity = models.PositiveIntegerField(default=1, verbose_name='Количество')

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'

    def __str__(self):
        return f'{self.product.name} x{self.quantity}'

    @property
    def subtotal(self):
        return self.product.discounted_price * self.quantity
