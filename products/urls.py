from django.urls import path

from .views import delete_product, product_list, replenish


urlpatterns = [
    path("products", product_list, name="product_list"),
    path("products/", product_list),
    path("products/<int:pk>/delete", delete_product, name="delete_product"),
    path("products/<int:pk>/delete/", delete_product),
    path("replenish/<int:count>", replenish, name="replenish"),
    path("replenish/<int:count>/", replenish),
]
