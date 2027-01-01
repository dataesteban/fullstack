"""Transporte HTTP con la biblioteca estándar."""

import http.client
import urllib.error
import urllib.request

from .errors import ConnectionFailed, ResponseTimeout

TIMEOUT_SECONDS = 12


class UrllibTransport:
    """Envía una petición y devuelve (estado, cuerpo en bytes)."""

    def __init__(self, timeout=TIMEOUT_SECONDS):
        self._timeout = timeout
        # La API está en la red local: no se pasa por proxies del sistema
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def send(self, method, url, headers, body=None):
        try:
            request = urllib.request.Request(url, data=body, headers=headers, method=method)
            with self._opener.open(request, timeout=self._timeout) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read()
        except urllib.error.URLError as error:
            # Falló al conectar o al enviar: el servidor no recibió la petición completa
            raise ConnectionFailed() from error
        except TimeoutError as error:
            raise ResponseTimeout() from error
        except (OSError, ValueError, http.client.HTTPException) as error:
            raise ConnectionFailed() from error
