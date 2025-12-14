from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from decimal import Decimal


class Product(models.Model):
    """Товар каталога."""
    name = models.CharField('Название товара', max_length=150)
    short_description = models.CharField('Краткое описание', max_length=255, blank=True)
    description = models.TextField('Полное описание', blank=True)
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2, default=Decimal('0.00'))
    image = models.ImageField('Фото товара', upload_to='img/', blank=True, null=True)
    image_url = models.URLField('Ссылка на изображение', blank=True)
    in_stock = models.BooleanField('В наличии', default=True)

    def __str__(self) -> str:
        return self.name


class ProductChangeLog(models.Model):
    """Журнал изменений по товарам для отображения на главной странице."""

    CHANGE_TYPE_CHOICES = [
        ('created', 'Создание товара'),
        ('price', 'Изменение цены'),
        ('stock', 'Изменение наличия'),
        ('other', 'Другое изменение'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='changes')
    change_type = models.CharField('Тип изменения', max_length=20, choices=CHANGE_TYPE_CHOICES)
    message = models.CharField('Описание изменения', max_length=255)
    created_at = models.DateTimeField('Дата изменения', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"[{self.created_at:%d.%m.%Y %H:%M}] {self.message}"


class Profile(models.Model):
    """Профиль пользователя с кошельком."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    wallet_balance = models.DecimalField('Баланс кошелька', max_digits=10, decimal_places=2, default=Decimal('0.00'))

    def __str__(self) -> str:
        return f"Профиль {self.user.username}"


class ProductReview(models.Model):
    """Отзыв о сайте/товарах (общее поле для отзыва о сайте)."""

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='Пользователь')
    name = models.CharField('Имя', max_length=100)
    text = models.TextField('Текст отзыва')
    created_at = models.DateTimeField('Дата отзыва', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"Отзыв от {self.name}"


class CartItem(models.Model):
    """Позиция в корзине пользователя."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cart_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.PositiveIntegerField('Количество', default=1)

    class Meta:
        unique_together = ('user', 'product')

    def __str__(self) -> str:
        return f"{self.product.name} x {self.quantity} для {self.user.username}"

    @property
    def total_price(self) -> Decimal:
        return self.product.price * self.quantity


class Order(models.Model):
    """Простой заказ после нажатия "Купить" с выбором адреса."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='orders')
    quantity = models.PositiveIntegerField('Количество', default=1)
    address = models.CharField('Адрес доставки', max_length=255)
    created_at = models.DateTimeField('Дата заказа', auto_now_add=True)

    def __str__(self) -> str:
        return f"Заказ #{self.id} от {self.user.username}"

    @property
    def total_price(self) -> Decimal:
        return self.product.price * self.quantity


# ===== СИГНАЛЫ =====


@receiver(post_save, sender=User)
def create_user_profile(sender, instance: User, created: bool, **kwargs):
    """Автоматически создаем профиль при регистрации пользователя."""
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance: User, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()


@receiver(post_save, sender=Product)
def log_product_created_or_updated(sender, instance: Product, created: bool, **kwargs):
    """Базовый лог на создание/обновление товара."""
    if created:
        ProductChangeLog.objects.create(
            product=instance,
            change_type='created',
            message=f'Товар "{instance.name}" добавлен в каталог.'
        )
    else:
        # Общее сообщение об изменении, детальная цена/наличие пишется в pre_save
        ProductChangeLog.objects.create(
            product=instance,
            change_type='other',
            message=f'Данные по товару "{instance.name}" были обновлены.'
        )


@receiver(pre_save, sender=Product)
def log_price_and_stock_changes(sender, instance: Product, **kwargs):
    """Логируем конкретно смену цены и наличия."""
    if not instance.pk:
        return

    try:
        old = Product.objects.get(pk=instance.pk)
    except Product.DoesNotExist:
        return

    if old.price != instance.price:
        ProductChangeLog.objects.create(
            product=instance,
            change_type='price',
            message=f'Цена на "{instance.name}" изменена с {old.price} на {instance.price}.'
        )

    if old.in_stock != instance.in_stock:
        if instance.in_stock:
            msg = f'Товар "{instance.name}" появился в наличии.'
        else:
            msg = f'Товар "{instance.name}" временно недоступен.'
        ProductChangeLog.objects.create(
            product=instance,
            change_type='stock',
            message=msg
        )
