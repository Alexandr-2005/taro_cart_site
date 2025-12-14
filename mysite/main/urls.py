from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('about', views.about, name='about'),
    path('contacted', views.contact, name='contact_forme'),

    # Авторизация / регистрация / выход
    path('auth', views.login_view, name='auth'),
    path('register', views.register, name='register'),
    path('logout', views.logout_view, name='logout'),

    # Каталог и корзина
    path('catalog', views.catalog, name='catalog'),
    path('product/<int:pk>/', views.product_detail, name='product_detail'),

    path('cart', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/item/<int:item_id>/update/', views.update_cart_item, name='update_cart_item'),
    path('cart/item/<int:item_id>/remove/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/buy/<int:item_id>/', views.buy_cart_item, name='buy_cart_item'),

    path('buy/<int:product_id>/', views.buy_product, name='buy_product'),

    # Кошелек
    path('wallet', views.wallet_view, name='wallet'),

    # Полная хроника изменений товаров
    path('changes', views.change_log_list, name='product_changes'),
]
