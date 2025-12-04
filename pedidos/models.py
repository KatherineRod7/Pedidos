from django.db import models

class Pedido(models.Model):
    estado = models.CharField(max_length=20, default='CREADO')
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Pedido {self.id} - {self.estado}"


class PedidoItem(models.Model):
    pedido = models.ForeignKey(Pedido, related_name='items', on_delete=models.CASCADE)
    product_id = models.CharField(max_length=100)
    quantity = models.IntegerField()

    def __str__(self):
        return f"{self.product_id} x {self.quantity} (pedido {self.pedido_id})"