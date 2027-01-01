"""Sesión por token. La contraseña nunca se guarda."""

USER_KEYS = ("id", "name", "email", "Tipo_usuario")


class Session:
    def __init__(self, store):
        self._store = store
        data = store.read()
        self.token = data.get("token")
        self.user = data.get("user")
        # Cambia al entrar y al salir: las respuestas de una sesión anterior se descartan
        self.generation = 0

    @property
    def is_open(self):
        return bool(self.token and self.user)

    def open(self, token, user):
        self.token = token
        self.generation += 1
        self.update_user(user)

    def update_user(self, user):
        """Datos nuevos de la misma sesión: las peticiones en curso siguen valiendo."""
        self.user = {key: user.get(key) for key in USER_KEYS}
        self._store.write({"token": self.token, "user": self.user})

    def close(self):
        self.token = None
        self.user = None
        self.generation += 1
        self._store.remove()
