from django.urls import path

from .views import (
    delete_product,
    inventory_alerts,
    inventory_list,
    inventory_replenish,
    product_list,
    replenish,
)


urlpatterns = [
    path("products", product_list, name="product_list"),
    path("products/", product_list),
    path("products/<int:pk>/delete", delete_product, name="delete_product"),
    path("products/<int:pk>/delete/", delete_product),
    path("replenish/<int:count>", replenish, name="replenish"),
    path("replenish/<int:count>/", replenish),
    path("inventory", inventory_list, name="inventory_list"),
    path("inventory/", inventory_list),
    path(
        "inventory/replenish/<int:count>",
        inventory_replenish,
        name="inventory_replenish",
    ),
    path("inventory/replenish/<int:count>/", inventory_replenish),
    path("inventory/alerts", inventory_alerts, name="inventory_alerts"),
    path("inventory/alerts/", inventory_alerts),
]
