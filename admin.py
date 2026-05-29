from django.contrib import admin
from .models import (
    AuditLog,
    Category,
    CustomerProfile,
    InventoryItem,
    MenuItem,
    Order,
    OrderItem,
    Reservation,
    RestaurantTable,
)


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('line_total',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'table', 'customer_name', 'status', 'subtotal', 'tax', 'total', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('customer_name', 'customer_email', 'customer_phone')
    inlines = [OrderItemInline]


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'preparation_minutes', 'is_available', 'is_featured')
    list_filter = ('category', 'is_available', 'is_featured')
    search_fields = ('name', 'description')


@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'current_stock', 'unit', 'reorder_level', 'supplier_name', 'is_low_stock')
    search_fields = ('name', 'supplier_name')


@admin.register(RestaurantTable)
class RestaurantTableAdmin(admin.ModelAdmin):
    list_display = ('table_number', 'qr_code', 'seats', 'status')
    list_filter = ('status',)


admin.site.register(Category)
admin.site.register(CustomerProfile)
admin.site.register(Reservation)
admin.site.register(AuditLog)
