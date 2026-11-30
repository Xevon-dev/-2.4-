from django.urls import path

from .views import product_list, replenish


urlpatterns = [
    path("products", product_list, name="product_list"),
    path("products/", product_list),
    path("replenish/<int:count>", replenish, name="replenish"),
    path("replenish/<int:count>/", replenish),
]
