import os
import hmac

from functools import wraps
from flask import request, jsonify, g


def obtener_clientes():

    return {
        "G10": os.getenv("WORKERD_API_KEY_G10", ""),
        "G11": os.getenv("WORKERD_API_KEY_G11", "")
    }


def autenticar_cliente(funcion):

    @wraps(funcion)
    def wrapper(*args, **kwargs):

        api_key = request.headers.get("X-API-Key", "")

        if not api_key:
            return jsonify({
                "error": "API Key requerida"
            }), 401

        clientes = obtener_clientes()

        coincidencias = []

        for cliente, clave in clientes.items():

            if clave and hmac.compare_digest(
                api_key.encode("utf-8"),
                clave.encode("utf-8")
            ):
                coincidencias.append(cliente)

        if len(coincidencias) != 1:
            return jsonify({
                "error": "Credenciales invalidas"
            }), 401

        g.client_id = coincidencias[0]

        return funcion(*args, **kwargs)

    return wrapper
