-- Optional reference schema for SmartBistro MySQL deployment.
-- The recommended method is to use Django migrations: python manage.py migrate

CREATE DATABASE IF NOT EXISTS smartbistro_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smartbistro_db;

-- Django will create the full schema through migrations. This file is included as a database reference artefact.
-- Core entities: Category, InventoryItem, MenuItem, RestaurantTable, Order, OrderItem, Reservation, CustomerProfile, AuditLog.
