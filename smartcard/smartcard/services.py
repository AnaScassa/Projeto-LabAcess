from django.conf import settings
from .models import PermissoesSistema
from .cruzamento import cruzamento_api

import os
import shortuuid


def vincular_por_matricula(usuario):
    matricula = str(usuario.matricula).strip()
    if len(matricula) <= 3:
        return False

    matricula_id = matricula[3:]

    user = PermissoesSistema.objects.filter(
        academic_id=matricula_id
    ).order_by("id_usuario").first()
    if not user:
        return False

    try:
        user_id = int(user.id_usuario)
    except (TypeError, ValueError):
        return False

    usuario.user_auth = user_id
    usuario.username_mrbs = user.username
    usuario.save(update_fields=["user_auth", "username_mrbs"])
    if user.username:
        cruzamento_api.delay(user_id, user.username)
    return True

def salvar_arquivo_temporario(arquivo):
    os.makedirs(settings.MEDIA_ROOT, exist_ok=True)

    nome = f"{shortuuid.uuid()}_{arquivo.name}"
    caminho = os.path.join(settings.MEDIA_ROOT, nome)

    with open(caminho, "wb") as destino:
        for chunk in arquivo.chunks():
            destino.write(chunk)

    return caminho