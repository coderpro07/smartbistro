from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from restaurant.models import Category, InventoryItem, MenuItem, RestaurantTable


class Command(BaseCommand):
    help = 'Seeds demo SmartBistro data for local testing and screenshots.'

    def handle(self, *args, **options):
        if not User.objects.filter(username='staff').exists():
            User.objects.create_user(username='staff', password='StaffPass123', is_staff=True)
            self.stdout.write(self.style.SUCCESS('Created staff user: staff / StaffPass123'))

        categories = [
            ('Starters', 'Small dishes for sharing', 1),
            ('Mains', 'Main meals and chef specials', 2),
            ('Drinks', 'Coffee, tea and cold drinks', 3),
            ('Desserts', 'Sweet items and after-meal dishes', 4),
        ]
        category_objs = {}
        for name, desc, order in categories:
            obj, _ = Category.objects.get_or_create(name=name, defaults={'description': desc, 'display_order': order})
            category_objs[name] = obj

        inventory_data = [
            ('Chicken Breast', 'kg', 30, 5, 'Fresh Farms Supplier'),
            ('Burger Patty', 'unit', 60, 10, 'Metro Meats'),
            ('Coffee Beans', 'kg', 12, 2, 'Local Roasters'),
            ('Chocolate Cake Slice', 'unit', 25, 5, 'Sweet Supply Co.'),
        ]
        inventory_objs = {}
        for name, unit, stock, reorder, supplier in inventory_data:
            obj, _ = InventoryItem.objects.get_or_create(
                name=name,
                defaults={'unit': unit, 'current_stock': stock, 'reorder_level': reorder, 'supplier_name': supplier},
            )
            inventory_objs[name] = obj

        menu_data = [
            ('Starters', 'Garlic Bread', 'Toasted bread with garlic butter', '8.50', None, 0, True),
            ('Starters', 'Crispy Calamari', 'Lightly fried calamari with lemon aioli', '15.00', None, 0, False),
            ('Mains', 'Grilled Chicken Bowl', 'Grilled chicken with seasonal vegetables and rice', '22.00', 'Chicken Breast', 0.25, True),
            ('Mains', 'Classic Burger', 'Beef burger with chips and house sauce', '19.50', 'Burger Patty', 1, True),
            ('Drinks', 'Flat White', 'Australian-style espresso coffee', '5.00', 'Coffee Beans', 0.05, True),
            ('Desserts', 'Chocolate Cake', 'Rich chocolate cake slice', '9.00', 'Chocolate Cake Slice', 1, False),
        ]
        for category, name, desc, price, inv_name, deduction, featured in menu_data:
            MenuItem.objects.get_or_create(
                category=category_objs[category],
                name=name,
                defaults={
                    'description': desc,
                    'price': price,
                    'inventory_item': inventory_objs.get(inv_name) if inv_name else None,
                    'stock_deduction_qty': deduction,
                    'is_featured': featured,
                    'is_available': True,
                },
            )

        for table_no in range(1, 9):
            RestaurantTable.objects.get_or_create(
                table_number=table_no,
                defaults={'qr_code': f'TABLE-{table_no:02d}', 'seats': 4 if table_no <= 6 else 6},
            )

        self.stdout.write(self.style.SUCCESS('SmartBistro demo data has been seeded successfully.'))
