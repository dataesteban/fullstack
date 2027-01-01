"""Errores de la API en el formato único de docs/api.md."""


class ApiError(Exception):
    """Respuesta de error del servidor o fallo al pedirla."""

    def __init__(self, message, status=None, fields=None, support_id=""):
        super().__init__(message)
        self.message = message
        self.status = status
        self.fields = fields or {}
        self.support_id = support_id


class ConnectionFailed(ApiError):
    """No hubo respuesta: sin red, servidor apagado, dirección errada o tiempo agotado."""

    def __init__(self, message="No hay conexión con el servidor."):
        super().__init__(message)


class ResponseTimeout(ConnectionFailed):
    """La petición se envió y el tiempo se agotó: el servidor pudo haberla atendido."""

    def __init__(self, message="El servidor tardó en responder."):
        super().__init__(message)
