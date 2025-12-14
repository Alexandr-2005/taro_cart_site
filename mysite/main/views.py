from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from news.models import Articles
from .models import Product, ProductChangeLog, ProductReview, CartItem, Order


# ===== ФОРМЫ =====


class ReviewForm(forms.ModelForm):
    class Meta:
        model = ProductReview
        fields = ['name', 'text']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ваше имя'}),
            'text': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Оставьте свой отзыв...', 'rows': 4}),
        }


class LoginForm(forms.Form):
    email = forms.EmailField(label='Почта', widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}))
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': '••••••••'}))


class RegisterForm(forms.Form):
    email = forms.EmailField(label='Почта', widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'you@example.com'}))
    password1 = forms.CharField(label='Пароль', widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    password2 = forms.CharField(label='Повтор пароля', widget=forms.PasswordInput(attrs={'class': 'form-control'}))


class AddressForm(forms.Form):
    address = forms.CharField(label='Адрес доставки', max_length=255, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Город, улица, дом, квартира'}))


class WalletTopUpForm(forms.Form):
    amount = forms.DecimalField(label='Сумма пополнения', max_digits=10, decimal_places=2, min_value=Decimal('0.01'), widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}))


# ===== ВЬЮХИ =====


def index(request):
    """Домашняя страница: лента изменений по товарам, новости и форма отзыва."""

    changes = ProductChangeLog.objects.select_related('product')[:10]
    news_list = Articles.objects.order_by('-date')[:5]
    reviews = ProductReview.objects.all()[:5]

    if request.method == 'POST':
        review_form = ReviewForm(request.POST)
        if review_form.is_valid():
            review = review_form.save(commit=False)
            if request.user.is_authenticated:
                review.user = request.user
                if not review.name:
                    review.name = request.user.username or (request.user.email or 'Неизвестный страж')
            review.save()
            messages.success(request, 'Ваш отзыв отправлен стражам Башни.')
            return redirect('home')
    else:
        initial = {}
        if request.user.is_authenticated:
            initial['name'] = request.user.username or request.user.email
        review_form = ReviewForm(initial=initial)

    context = {
        'title': 'Башня — Дом стражей',
        'changes': changes,
        'news_list': news_list,
        'reviews': reviews,
        'review_form': review_form,
    }
    return render(request, 'main/index.html', context)


def about(request):
    return render(request, 'main/about.html', {'title': 'Страница про нас'})


def contact(request):
    return render(request, 'main/contact.html', {'title': 'Обратись к нам'})


def login_view(request):
    """Авторизация по почте и паролю."""

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request, username=email, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, 'Добро пожаловать обратно в Башню.')
                return redirect('home')
            else:
                form.add_error(None, 'Неверная почта или пароль.')
    else:
        form = LoginForm()

    return render(request, 'main/auth.html', {'title': 'Возвращение воина', 'form': form})


def register(request):
    """Регистрация по почте и паролю. После регистрации — редирект на home."""

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password1 = form.cleaned_data['password1']
            password2 = form.cleaned_data['password2']

            if password1 != password2:
                form.add_error('password2', 'Пароли не совпадают.')
            elif User.objects.filter(username=email).exists():
                form.add_error('email', 'Пользователь с такой почтой уже существует.')
            else:
                user = User.objects.create_user(username=email, email=email, password=password1)
                login(request, user)
                messages.success(request, 'Вы посвящены в Орден. Добро пожаловать в Башню!')
                return redirect('home')
    else:
        form = RegisterForm()

    return render(request, 'main/register.html', {'title': 'Посвящение в орден', 'form': form})


def logout_view(request):
    """Выход пользователя."""

    logout(request)
    messages.info(request, 'Вы покинули Башню. Врата всегда открыты для возвращения.')
    return redirect('home')


@login_required(login_url='auth')
def catalog(request):
    """Каталог товаров с фильтрацией по названию через поиск."""

    query = request.GET.get('q', '').strip()
    products = Product.objects.all()
    if query:
        products = products.filter(name__icontains=query)
    products = products.order_by('name')

    context = {
        'title': 'Каталог реликвий',
        'products': products,
        'query': query,
    }
    return render(request, 'main/catalog.html', context)


@login_required(login_url='auth')
def add_to_cart(request, product_id: int):
    """Добавление товара в корзину."""

    product = get_object_or_404(Product, pk=product_id)

    if not product.in_stock:
        messages.error(request, 'Этот товар сейчас недоступен.')
        return redirect('catalog')

    if request.method == 'POST':
        cart_item, created = CartItem.objects.get_or_create(user=request.user, product=product)
        if not created:
            cart_item.quantity += 1
        cart_item.save()
        messages.success(request, f'"{product.name}" добавлен в вашу корзину.')

    return redirect('catalog')


@login_required(login_url='auth')
def cart_view(request):
    """Страница корзины с товарами, количеством и общей стоимостью."""

    items = CartItem.objects.filter(user=request.user).select_related('product')
    total_sum = sum((item.total_price for item in items), Decimal('0.00'))

    context = {
        'title': 'Корзина заказов',
        'items': items,
        'total_sum': total_sum,
    }
    return render(request, 'main/cart.html', context)


@login_required(login_url='auth')
def buy_product(request, product_id: int):
    """Оформление заказа с выбором адреса доставки.

    Списывает стоимость товара с кошелька пользователя, если средств достаточно.
    """

    product = get_object_or_404(Product, pk=product_id)
    profile = request.user.profile

    if request.method == 'POST':
        form = AddressForm(request.POST)
        if form.is_valid():
            total_price = product.price
            if profile.wallet_balance < total_price:
                messages.error(
                    request,
                    'Недостаточно монет в кошельке. Пополните баланс перед покупкой.',
                )
                return redirect('wallet')

            # списываем средства и создаём заказ
            profile.wallet_balance -= total_price
            profile.save()

            address = form.cleaned_data['address']
            Order.objects.create(user=request.user, product=product, quantity=1, address=address)
            messages.success(
                request,
                f'Заказ на "{product.name}" оформлен. Курьеры уже седлают коней.',
            )
            return redirect('catalog')
    else:
        form = AddressForm()

    context = {
        'title': f'Заказ: {product.name}',
        'product': product,
        'form': form,
    }
    return render(request, 'main/buy_product.html', context)


@login_required(login_url='auth')
def wallet_view(request):
    """Просмотр и пополнение кошелька пользователя."""

    profile = request.user.profile

    if request.method == 'POST':
        form = WalletTopUpForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data['amount']
            profile.wallet_balance += amount
            profile.save()
            messages.success(request, f'Кошелек пополнен на {amount} монет Башни.')
            return redirect('wallet')
    else:
        form = WalletTopUpForm()

    context = {
        'title': 'Кошелек стража',
        'profile': profile,
        'form': form,
    }
    return render(request, 'main/wallet.html', context)


# ===== ДОПОЛНИТЕЛЬНЫЕ ВЬЮХИ =====


@login_required(login_url='auth')
def product_detail(request, pk: int):
    """Детальная страница товара."""

    product = get_object_or_404(Product, pk=pk)
    return render(
        request,
        'main/product_detail.html',
        {
            'title': product.name,
            'product': product,
        },
    )


@login_required(login_url='auth')
def change_log_list(request):
    """Полная история изменений товаров (для авторизованных)."""

    changes = ProductChangeLog.objects.select_related('product')
    return render(
        request,
        'main/product_changes.html',
        {
            'title': 'Хроника изменений товаров',
            'changes': changes,
        },
    )


@require_POST
@login_required(login_url='auth')
def update_cart_item(request, item_id: int):
    """Изменение количества позиции в корзине."""

    item = get_object_or_404(CartItem, pk=item_id, user=request.user)
    try:
        qty = int(request.POST.get('quantity', item.quantity))
    except (TypeError, ValueError):
        qty = item.quantity

    if qty <= 0:
        item.delete()
        messages.info(request, f'Товар "{item.product.name}" удалён из корзины.')
    else:
        item.quantity = qty
        item.save()
        messages.success(request, f'Количество товара "{item.product.name}" обновлено.')

    return redirect('cart')


@require_POST
@login_required(login_url='auth')
def remove_from_cart(request, item_id: int):
    """Удаление позиции из корзины."""

    item = get_object_or_404(CartItem, pk=item_id, user=request.user)
    item.delete()
    messages.info(request, f'Товар "{item.product.name}" удалён из корзины.')
    return redirect('cart')


@login_required(login_url='auth')
def buy_cart_item(request, item_id: int):
    """Оформление заказа для товара из корзины с учётом количества.

    Проверяет баланс кошелька и списывает общую стоимость.
    """ 

    item = get_object_or_404(CartItem, pk=item_id, user=request.user)
    product = item.product
    profile = request.user.profile

    if request.method == 'POST':
        form = AddressForm(request.POST)
        if form.is_valid():
            total_price = item.total_price
            if profile.wallet_balance < total_price:
                messages.error(
                    request,
                    'Недостаточно монет в кошельке для оплаты этого заказа. Пополните баланс.',
                )
                return redirect('wallet')

            # списываем средства и создаём заказ
            profile.wallet_balance -= total_price
            profile.save()

            address = form.cleaned_data['address']
            quantity = item.quantity
            Order.objects.create(
                user=request.user,
                product=product,
                quantity=quantity,
                address=address,
            )
            item.delete()
            messages.success(
                request,
                f'Заказ на "{product.name}" (x{quantity}) оформлен. Курьеры уже седлают коней.',
            )
            return redirect('cart')
    else:
        form = AddressForm()

    return render(
        request,
        'main/buy_product.html',
        {
            'title': f'Заказ: {product.name}',
            'product': product,
            'form': form,
            'quantity': item.quantity,
            'total_price': item.total_price,
        },
    )
