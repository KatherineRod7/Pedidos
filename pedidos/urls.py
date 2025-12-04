"""
URL configuration for pedidos project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from .views import (
    home,
    health,
    OrderView,
    login_view,
    crear_pedido_page,
    listar_pedidos_page,
    listar_items_page,
    listar_usuarios_page,
)

urlpatterns = [
    path("admin/", admin.site.urls),

    # API "técnica"
    path("health", health),
    path("orders", OrderView.as_view()),

    
    path("", home), 
    path("login", login_view, name="login"),
    path("ui/crear-pedido", crear_pedido_page, name="crear_pedido_page"),
    path("ui/pedidos", listar_pedidos_page, name="listar_pedidos_page"),
    path("ui/items", listar_items_page, name="listar_items_page"),
    path("ui/usuarios", listar_usuarios_page, name="listar_usuarios_page"),
]