from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Category(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['display_order', 'name']
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class InventoryItem(TimeStampedModel):
    UNIT_CHOICES = [
        ('kg', 'Kilograms'),
        ('g', 'Grams'),
        ('l', 'Litres'),
        ('ml', 'Millilitres'),
        ('unit', 'Units'),
    ]

    name = models.CharField(max_length=120, unique=True)
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default='unit')
    current_stock = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reorder_level = models.DecimalField(max_digits=10, decimal_places=2, default=5)
    supplier_name = models.CharField(max_length=120, blank=True)

    class Meta:
        ordering = ['name']

    @property
    def is_low_stock(self):
        return self.current_stock <= self.reorder_level

    def reduce_stock(self, qty):
        qty = Decimal(str(qty))
        self.current_stock = max(Decimal('0'), self.current_stock - qty)
        self.save(update_fields=['current_stock', 'updated_at'])

    def __str__(self):
        return f'{self.name} ({self.current_stock} {self.unit})'


class MenuItem(TimeStampedModel):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='menu_items')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    preparation_minutes = models.PositiveIntegerField(default=10)
    is_available = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    inventory_item = models.ForeignKey(
        InventoryItem,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='menu_items',
        help_text='Optional main inventory item reduced when this dish is ordered.',
    )
    stock_deduction_qty = models.DecimalField(max_digits=8, decimal_places=2, default=1)

    class Meta:
        ordering = ['category__display_order', 'name']
        unique_together = ('category', 'name')

    def __str__(self):
        return self.name


class RestaurantTable(TimeStampedModel):
    STATUS_CHOICES = [
        ('AVAILABLE', 'Available'),
        ('OCCUPIED', 'Occupied'),
        ('RESERVED', 'Reserved'),
        ('CLEANING', 'Cleaning'),
    ]

    table_number = models.PositiveIntegerField(unique=True)
    qr_code = models.SlugField(max_length=50, unique=True)
    seats = models.PositiveIntegerField(default=4)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE')

    class Meta:
        ordering = ['table_number']

    def __str__(self):
        return f'Table {self.table_number}'


class CustomerProfile(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='customer_profile')
    phone = models.CharField(max_length=30, blank=True)
    loyalty_points = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Order(TimeStampedModel):
    STATUS_CHOICES = [
        ('NEW', 'New'),
        ('PREPARING', 'Preparing'),
        ('READY', 'Ready'),
        ('SERVED', 'Served'),
        ('CANCELLED', 'Cancelled'),
    ]

    table = models.ForeignKey(RestaurantTable, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    customer_name = models.CharField(max_length=120, blank=True)
    customer_email = models.EmailField(blank=True)
    customer_phone = models.CharField(max_length=30, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='NEW')
    notes = models.TextField(blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ['-created_at']

    def recalculate_totals(self):
        subtotal = sum(item.line_total for item in self.items.all())
        self.subtotal = Decimal(subtotal).quantize(Decimal('0.01'))
        self.tax = (self.subtotal * Decimal('0.10')).quantize(Decimal('0.01'))
        self.total = (self.subtotal + self.tax).quantize(Decimal('0.01'))
        self.save(update_fields=['subtotal', 'tax', 'total', 'updated_at'])

    def mark_status(self, status):
        valid_statuses = dict(self.STATUS_CHOICES)
        if status not in valid_statuses:
            raise ValueError('Invalid order status')
        self.status = status
        self.save(update_fields=['status', 'updated_at'])

    def __str__(self):
        return f'Order #{self.id} - {self.status}'


class OrderItem(TimeStampedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    menu_item = models.ForeignKey(MenuItem, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        ordering = ['id']

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    def save(self, *args, **kwargs):
        if not self.unit_price:
            self.unit_price = self.menu_item.price
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.quantity} x {self.menu_item.name}'


class Reservation(TimeStampedModel):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('CONFIRMED', 'Confirmed'),
        ('CANCELLED', 'Cancelled'),
        ('COMPLETED', 'Completed'),
    ]

    customer_name = models.CharField(max_length=120)
    customer_email = models.EmailField(blank=True)
    customer_phone = models.CharField(max_length=30)
    booking_time = models.DateTimeField(default=timezone.now)
    party_size = models.PositiveIntegerField(default=2)
    table = models.ForeignKey(RestaurantTable, on_delete=models.SET_NULL, null=True, blank=True, related_name='reservations')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    special_request = models.TextField(blank=True)

    class Meta:
        ordering = ['booking_time']

    def __str__(self):
        return f'{self.customer_name} - {self.booking_time:%Y-%m-%d %H:%M}'


class AuditLog(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=150)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.action
