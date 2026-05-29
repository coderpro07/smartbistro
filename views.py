from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import CustomerOrderForm, ReservationForm
from .models import Category, InventoryItem, MenuItem, Order, OrderItem, Reservation, RestaurantTable


def home(request):
    categories = Category.objects.filter(is_active=True).prefetch_related('menu_items')
    featured_items = MenuItem.objects.filter(is_available=True, is_featured=True)[:6]
    tables = RestaurantTable.objects.all()
    return render(request, 'restaurant/home.html', {
        'categories': categories,
        'featured_items': featured_items,
        'tables': tables,
    })


def menu_by_table(request, qr_code):
    table = get_object_or_404(RestaurantTable, qr_code=qr_code)
    categories = Category.objects.filter(is_active=True).prefetch_related('menu_items')
    form = CustomerOrderForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        selected_items = []
        for item in MenuItem.objects.filter(is_available=True):
            raw_qty = request.POST.get(f'qty_{item.id}', '0')
            try:
                qty = int(raw_qty)
            except ValueError:
                qty = 0
            if qty > 0:
                selected_items.append((item, qty))

        if not selected_items:
            messages.error(request, 'Please select at least one menu item before submitting your order.')
        else:
            order = form.save(commit=False)
            order.table = table
            order.status = 'NEW'
            order.save()

            for item, qty in selected_items:
                OrderItem.objects.create(
                    order=order,
                    menu_item=item,
                    quantity=qty,
                    unit_price=item.price,
                )
                if item.inventory_item:
                    item.inventory_item.reduce_stock(item.stock_deduction_qty * Decimal(qty))

            order.recalculate_totals()
            table.status = 'OCCUPIED'
            table.save(update_fields=['status', 'updated_at'])
            messages.success(request, f'Order #{order.id} has been placed successfully.')
            return redirect('restaurant:order_success', order_id=order.id)

    return render(request, 'restaurant/menu.html', {
        'table': table,
        'categories': categories,
        'form': form,
    })


def order_success(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related('items__menu_item'), id=order_id)
    return render(request, 'restaurant/order_success.html', {'order': order})


def reservations(request):
    form = ReservationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        reservation = form.save()
        if reservation.table:
            reservation.table.status = 'RESERVED'
            reservation.table.save(update_fields=['status', 'updated_at'])
        messages.success(request, 'Reservation request has been saved. Staff will confirm it shortly.')
        return redirect('restaurant:reservations')

    upcoming = Reservation.objects.filter(booking_time__gte=timezone.now()).order_by('booking_time')[:10]
    return render(request, 'restaurant/reservations.html', {'form': form, 'upcoming': upcoming})


@login_required
def staff_dashboard(request):
    active_orders = Order.objects.exclude(status__in=['SERVED', 'CANCELLED']).select_related('table')[:10]
    low_stock = [item for item in InventoryItem.objects.all() if item.is_low_stock]
    pending_reservations = Reservation.objects.filter(status='PENDING').order_by('booking_time')[:5]
    table_summary = RestaurantTable.objects.values('status').annotate(total=Count('id')).order_by('status')
    return render(request, 'restaurant/staff_dashboard.html', {
        'active_orders': active_orders,
        'low_stock': low_stock,
        'pending_reservations': pending_reservations,
        'table_summary': table_summary,
    })


@login_required
def kitchen_display(request):
    orders = Order.objects.filter(status__in=['NEW', 'PREPARING', 'READY']).prefetch_related('items__menu_item').select_related('table')
    return render(request, 'restaurant/kitchen.html', {'orders': orders})


@login_required
def update_order_status(request, order_id, status):
    order = get_object_or_404(Order, id=order_id)
    try:
        order.mark_status(status.upper())
        messages.success(request, f'Order #{order.id} status updated to {order.get_status_display()}.')
        if order.status == 'SERVED' and order.table:
            order.table.status = 'CLEANING'
            order.table.save(update_fields=['status', 'updated_at'])
    except ValueError:
        messages.error(request, 'Invalid status selected.')
    return redirect(request.META.get('HTTP_REFERER', 'restaurant:kitchen_display'))


@login_required
def inventory_dashboard(request):
    inventory_items = InventoryItem.objects.all()
    return render(request, 'restaurant/inventory.html', {'inventory_items': inventory_items})


@login_required
def analytics_dashboard(request):
    today = timezone.localdate()
    orders_today = Order.objects.filter(created_at__date=today)
    total_sales = orders_today.exclude(status='CANCELLED').aggregate(total=Sum('total'))['total'] or Decimal('0.00')
    status_breakdown = Order.objects.values('status').annotate(total=Count('id')).order_by('status')
    top_items = (
        OrderItem.objects.values('menu_item__name')
        .annotate(total_qty=Sum('quantity'), revenue=Sum('unit_price'))
        .order_by('-total_qty')[:5]
    )
    return render(request, 'restaurant/analytics.html', {
        'orders_today': orders_today.count(),
        'total_sales': total_sales,
        'status_breakdown': status_breakdown,
        'top_items': top_items,
    })
