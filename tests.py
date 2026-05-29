from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse
from .models import Category, InventoryItem, MenuItem, Order, Reservation, RestaurantTable


class SmartBistroModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Mains', display_order=1)
        self.inventory = InventoryItem.objects.create(name='Burger Patty', unit='unit', current_stock=20, reorder_level=3)
        self.item = MenuItem.objects.create(
            category=self.category,
            name='Classic Burger',
            description='House burger with chips',
            price='18.50',
            inventory_item=self.inventory,
            stock_deduction_qty=1,
        )
        self.table = RestaurantTable.objects.create(table_number=1, qr_code='TABLE-01', seats=4)

    def test_order_total_calculation(self):
        order = Order.objects.create(table=self.table, customer_name='Test Customer')
        order.items.create(menu_item=self.item, quantity=2, unit_price=self.item.price)
        order.recalculate_totals()
        self.assertEqual(str(order.subtotal), '37.00')
        self.assertEqual(str(order.tax), '3.70')
        self.assertEqual(str(order.total), '40.70')

    def test_inventory_low_stock_property(self):
        self.inventory.current_stock = 2
        self.inventory.save()
        self.assertTrue(self.inventory.is_low_stock)


class SmartBistroViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='staff', password='StrongPass123')
        self.category = Category.objects.create(name='Drinks', display_order=1)
        self.inventory = InventoryItem.objects.create(name='Coffee Beans', unit='kg', current_stock=10, reorder_level=2)
        self.item = MenuItem.objects.create(
            category=self.category,
            name='Flat White',
            price='5.00',
            inventory_item=self.inventory,
            stock_deduction_qty='0.05',
        )
        self.table = RestaurantTable.objects.create(table_number=1, qr_code='TABLE-01', seats=4)

    def test_home_page_loads(self):
        response = self.client.get(reverse('restaurant:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'SmartBistro')

    def test_customer_can_place_order(self):
        response = self.client.post(reverse('restaurant:menu_by_table', args=[self.table.qr_code]), {
            'customer_name': 'Ava Customer',
            'customer_email': 'ava@example.com',
            'customer_phone': '0400000000',
            'notes': 'No sugar',
            f'qty_{self.item.id}': '2',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.first()
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.table.status, 'OCCUPIED')

    def test_staff_dashboard_requires_login(self):
        response = self.client.get(reverse('restaurant:staff_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_staff_dashboard_loads_after_login(self):
        self.client.login(username='staff', password='StrongPass123')
        response = self.client.get(reverse('restaurant:staff_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Staff Dashboard')

    def test_reservation_form_submission(self):
        response = self.client.post(reverse('restaurant:reservations'), {
            'customer_name': 'Mia Booking',
            'customer_email': 'mia@example.com',
            'customer_phone': '0411111111',
            'booking_time': '2030-05-29T18:30',
            'party_size': 4,
            'table': self.table.id,
            'special_request': 'Window table',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Reservation.objects.count(), 1)
