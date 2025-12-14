from django.contrib import admin
from .models import Product, ProductChangeLog, Profile, ProductReview, CartItem, Order


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'in_stock')
    search_fields = ('name',)
    list_filter = ('in_stock',)


@admin.register(ProductChangeLog)
class ProductChangeLogAdmin(admin.ModelAdmin):
    list_display = ('product', 'change_type', 'created_at')
    list_filter = ('change_type', 'created_at')
    search_fields = ('product__name', 'message')


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'wallet_balance')
    search_fields = ('user__username', 'user__email')


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    search_fields = ('name', 'text')


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'quantity')
    search_fields = ('user__username', 'product__name')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'product', 'quantity', 'address', 'created_at')
    search_fields = ('user__username', 'product__name', 'address')
