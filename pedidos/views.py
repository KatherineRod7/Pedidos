from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from .models import Pedido, PedidoItem
import requests
import json


def home(request):
    return JsonResponse({"message": "Microservicio de pedidos en ejecución"})


def health(request):
    return JsonResponse({"status": "ok", "service": "pedidos"})


@method_decorator(csrf_exempt, name="dispatch")
class OrderView(View):
    """
    POST /orders

    Body esperado:
    {
      "items": [
        { "product_id": "P001", "quantity": 2 },
        { "product_id": "P002", "quantity": 1 }
      ]
    }

    Header:
      Authorization: Bearer <token>
    """

    def post(self, request):
        # 1. Leer Authorization
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JsonResponse(
                {"detalle": "Falta header Authorization con Bearer token"},
                status=401,
            )

        token = auth_header.replace("Bearer ", "")

        # 2. Leer body JSON
        try:
            data = json.loads(request.body or "{}")
            items = data.get("items", [])
        except json.JSONDecodeError:
            return JsonResponse({"detalle": "JSON inválido"}, status=400)

        if not items:
            return JsonResponse({"detalle": "Faltan items"}, status=400)

        # URLs de otros microservicios en LOCAL
        seguridad_url = "http://localhost:8003"
        inventario_url = "http://localhost:8002"

        # 3. Validar con microservicio de seguridad
        try:
            resp_seg = requests.post(
                f"{seguridad_url}/auth/validate",
                json={"token": token, "accion": "CREAR_PEDIDO"},
                timeout=5,
            )
        except Exception:
            return JsonResponse(
                {"detalle": "Microservicio de seguridad no disponible"},
                status=503,
            )

        if resp_seg.status_code != 200 or not resp_seg.json().get("permitido"):
            return JsonResponse({"detalle": "No autorizado"}, status=403)

        # 4. Verificar stock en inventario
        try:
            resp_inv = requests.post(
                f"{inventario_url}/stock/check",
                json={"items": items},
                timeout=5,
            )
        except Exception:
            return JsonResponse(
                {"detalle": "Microservicio de inventario no disponible"},
                status=503,
            )

        cuerpo_inv = resp_inv.json()
        if not cuerpo_inv.get("ok", False):
            return JsonResponse(
                {
                    "detalle": "Stock insuficiente",
                    "insufficient": cuerpo_inv.get("insufficient", []),
                },
                status=400,
            )

        # 5. Guardar pedido en la BD (AQUÍ está el cambio importante)
        pedido = Pedido.objects.create(estado='CREADO')
        for item in items:
            PedidoItem.objects.create(
                pedido=pedido,
                product_id=item["product_id"],
                quantity=item["quantity"],
            )

        # 6. Respuesta
        return JsonResponse(
            {
                "mensaje": "Pedido creado",
                "pedido_id": pedido.id,
                "items": items,
            },
            status=201,
        )
    
def login_view(request):
    mensaje = None
    if request.method == "POST":
        email = request.POST.get("email")
        token = request.POST.get("token")

        # En el futuro aquí redirigiremos a Auth0.
        # Por ahora, guardamos el "token" en la sesión de Django.
        request.session["usuario_email"] = email
        request.session["usuario_token"] = token
        mensaje = f"Sesión iniciada como {email}"

    return render(request, "login.html", {"mensaje": mensaje})


def crear_pedido_page(request):
    mensaje_ok = None
    mensaje_error = None
    token = request.session.get("usuario_token", "")

    if request.method == "POST":
        token_form = request.POST.get("token") or token
        p1_id = request.POST.get("product1_id")
        p1_qty = int(request.POST.get("product1_qty") or 0)
        p2_id = request.POST.get("product2_id")
        p2_qty = int(request.POST.get("product2_qty") or 0)

        items = []
        if p1_id and p1_qty > 0:
            items.append({"product_id": p1_id, "quantity": p1_qty})
        if p2_id and p2_qty > 0:
            items.append({"product_id": p2_id, "quantity": p2_qty})

        if not items:
            mensaje_error = "Debes ingresar al menos un item."
        elif not token_form:
            mensaje_error = "No hay token (haz login primero)."
        else:
            # Llamar a la propia API /orders del microservicio de pedidos
            try:
                resp = requests.post(
                    "http://localhost:8001/orders",
                    headers={"Authorization": f"Bearer {token_form}"},
                    json={"items": items},
                    timeout=5,
                )
                if resp.status_code == 201:
                    mensaje_ok = "Pedido creado correctamente."
                else:
                    mensaje_error = f"Error al crear pedido: {resp.text}"
            except Exception as e:
                mensaje_error = f"Error llamando al servicio de pedidos: {e}"

    contexto = {
        "token": token,
        "mensaje_ok": mensaje_ok,
        "mensaje_error": mensaje_error,
    }
    return render(request, "crearPedido.html", contexto)


def listar_pedidos_page(request):
    mensaje_ok = None

    if request.method == "POST":
        # Marcar como COMPLETADO (solo en la BD de pedidos)
        pedido_id = request.POST.get("pedido_id")
        try:
            pedido = Pedido.objects.get(id=pedido_id)
            pedido.estado = "COMPLETADO"
            pedido.save()
            mensaje_ok = f"Pedido {pedido_id} marcado como COMPLETADO."
        except Pedido.DoesNotExist:
            mensaje_ok = f"El pedido {pedido_id} no existe."

    # Traer todos los pedidos de la BD
    pedidos_qs = Pedido.objects.all().order_by("-creado_en")
    pedidos = [
        {"id": p.id, "estado": p.estado}
        for p in pedidos_qs
    ]

    return render(
        request,
        "listarPedidos.html",
        {"pedidos": pedidos, "mensaje_ok": mensaje_ok},
    )

def listar_items_page(request):
    items = []
    error = None

    try:
        resp = requests.get("http://localhost:8002/products", timeout=5)
        if resp.status_code == 200:
            items = resp.json()
        else:
            error = f"Error desde inventario: {resp.status_code}"
    except Exception as e:
        error = f"No se pudo contactar al microservicio de inventario: {e}"

    return render(
        request,
        "listarItems.html",
        {"items": items, "error": error},
    )


def listar_usuarios_page(request):
    # Cuando tengas un endpoint en el microservicio de seguridad, cámbialo aquí.
    usuarios = []
    error = "Aún no se ha implementado la API de usuarios en el microservicio de seguridad."

    return render(
        request,
        "listarUsuarios.html",
        {"usuarios": usuarios, "error": error},
    )