from collections import defaultdict
from datetime import date, datetime, time, timedelta
from math import isfinite

from django.db.models import Count
from django.http import JsonResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTStatelessUserAuthentication

from ..authentication import TraefikClientCertificateAuthentication
from ..models import Acesso, ConfigPorta, MrbsEntry, Usuario


def _ultimos_acessos_por_usuario(acessos):
    ultimos_acessos = {}

    for acesso in acessos:
        usuario_id = acesso["usuario_id"]
        if usuario_id not in ultimos_acessos:
            ultimos_acessos[usuario_id] = acesso

    return list(ultimos_acessos.values())


def _calcular_tempo_acessos():
    acessos = (
        Acesso.objects.filter(
            usuario__esta_ativo=True,
            desc_area="CCS_LAB",
            data_acesso__isnull=False,
        )
        .order_by("usuario_id", "data_acesso", "id")
        .values("usuario_id", "data_acesso", "ent_sai")
    )
    entradas_por_usuario = {}
    minutos_por_usuario = defaultdict(int)
    minutos_por_mes = defaultdict(int)

    for acesso in acessos.iterator(chunk_size=2_000):
        usuario_id = acesso["usuario_id"]
        data_acesso = acesso["data_acesso"]

        if acesso["ent_sai"] == "1":
            entradas_por_usuario[usuario_id] = data_acesso
            continue

        entrada = entradas_por_usuario.pop(usuario_id, None)
        if entrada is None:
            continue

        minutos = int((data_acesso - entrada).total_seconds() // 60)
        if 0 < minutos <= 600:
            minutos_por_usuario[usuario_id] += minutos
            mes_entrada = timezone.localtime(entrada).strftime("%Y-%m")
            minutos_por_mes[mes_entrada] += minutos

    return minutos_por_usuario, minutos_por_mes


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def lista_acessos(request):
    acessos = Acesso.objects.filter(usuario__esta_ativo=True).values(
        "id",
        "usuario_id",
        "data_acesso",
        "desc_evento",
        "desc_area",
        "desc_leitor",
        "ent_sai",
    )
    return Response(list(acessos), status=status.HTTP_200_OK)


@api_view(["GET"])
@authentication_classes([JWTStatelessUserAuthentication, TraefikClientCertificateAuthentication])
@permission_classes([IsAuthenticated])
def usuarios_ativos(request):
    hoje = date.today()
    acessos = (
        Acesso.objects.filter(data_acesso__date=hoje, usuario__esta_ativo=True)
        .order_by("usuario_id", "-data_acesso")
        .values("id", "usuario_id", "data_acesso", "desc_evento", "desc_area", "ent_sai")
    )
    return JsonResponse(_ultimos_acessos_por_usuario(acessos), safe=False)


@api_view(["GET"])
@authentication_classes([JWTStatelessUserAuthentication, TraefikClientCertificateAuthentication])
@permission_classes([IsAuthenticated])
def usuarios_ativos_por_porta(request):
    configuracoes = list(
        ConfigPorta.objects.order_by("porta").values_list("porta", "apontamento")
    )
    nos_por_apontamento = {}
    nos_por_porta = {}

    for porta, apontamento in configuracoes:
        codigo = str(apontamento).strip()
        if codigo == "0":
            continue

        segmentos = codigo.split(".")
        if any(not segmento.isdigit() or int(segmento) == 0 for segmento in segmentos):
            raise ValueError(f"Código de hierarquia inválido para a porta {porta}: {codigo!r}")
        if codigo in nos_por_apontamento:
            raise ValueError(f"Código de hierarquia duplicado: {codigo!r}")

        no = {
            "porta": porta,
            "apontamento": codigo,
            "usuarios": [],
            "filhos": [],
        }
        nos_por_apontamento[codigo] = no
        nos_por_porta[porta] = no

    portas_ativas = [
        porta for porta in nos_por_porta
    ]
    acessos = (
        Acesso.objects.filter(
            data_acesso__date=date.today(),
            usuario__esta_ativo=True,
            desc_area__in=portas_ativas,
        )
        .order_by("usuario_id", "desc_area", "-data_acesso", "-id")
        .values(
            "usuario_id",
            "usuario__nome_usuario",
            "desc_area",
            "ent_sai",
            "data_acesso",
        )
    )
    eventos_processados = set()

    for acesso in acessos.iterator(chunk_size=2_000):
        chave_evento = (acesso["usuario_id"], acesso["desc_area"])
        if chave_evento in eventos_processados:
            continue

        eventos_processados.add(chave_evento)
        if acesso["ent_sai"] != "1":
            continue

        nos_por_porta[acesso["desc_area"]]["usuarios"].append(
            {
                "usuario_id": acesso["usuario_id"],
                "nome_usuario": acesso["usuario__nome_usuario"],
                "data_acesso": acesso["data_acesso"],
            }
        )

    nos_ordenados = sorted(
        nos_por_apontamento.items(),
        key=lambda item: tuple(int(segmento) for segmento in item[0].split(".")),
    )
    raizes = []

    for codigo, no in nos_ordenados:
        no["usuarios"].sort(
            key=lambda usuario: usuario["data_acesso"],
            reverse=True,
        )
        codigo_pai = codigo.rpartition(".")[0]
        pai = nos_por_apontamento.get(codigo_pai) if codigo_pai else None
        if pai:
            pai["filhos"].append(no)
        else:
            raizes.append(no)

    return Response(raizes, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acessos_erro(request):
    acessos = Acesso.objects.filter(apontamento__in=[1, 2], usuario__esta_ativo=True).values(
        "id",
        "data_acesso",
        "desc_evento",
        "usuario_id",
        "apontamento",
    )
    return Response(list(acessos), status=status.HTTP_200_OK)


@api_view(["PATCH"])
@permission_classes([IsAuthenticated])
def mudar_apontamento(request, id):
    try:
        acesso = Acesso.objects.get(id=id, usuario__esta_ativo=True)
        acesso.apontamento = 3
        acesso.save()
        return Response({"msg": "Apontamento desativado com sucesso"})
    except Acesso.DoesNotExist:
        return Response({"erro": "Não encontrado"}, status=404)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def cruzamentos_api(request):
    cruzamentos = (
        Acesso.objects.select_related("usuario")
        .filter(eh_agendado=False, usuario__esta_ativo=True)
        .order_by("-data_acesso")
    )

    return Response(
        [
            {
                "id": cruzamento.id,
                "matricula": cruzamento.usuario.matricula,
                "usuario": cruzamento.usuario.nome_usuario,
                "data_acesso": cruzamento.data_acesso,
            }
            for cruzamento in cruzamentos
        ]
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acessos_agendados(request):
    acessos = (
        Acesso.objects.filter(
            eh_agendado=True,
            ent_sai="1",
            usuario__esta_ativo=True,
        )
        .exclude(usuario__categoriaUsuario="FUNCIONARIO")
        .values("usuario__matricula", "usuario__nome_usuario")
        .annotate(quantidade=Count("id"))
        .order_by("-quantidade")
    )

    return Response(
        [
            {
                "matricula": acesso["usuario__matricula"],
                "usuario": acesso["usuario__nome_usuario"],
                "quantidade": acesso["quantidade"],
            }
            for acesso in acessos
        ]
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def agendamentos_nao_utilizados(request):
    agendamentos = MrbsEntry.objects.using("mariadb").all()

    usuarios = (
        Usuario.objects.filter(esta_ativo=True)
        .exclude(username_mrbs__isnull=True)
        .exclude(username_mrbs="")
        .exclude(categoriaUsuario="FUNCIONARIO")
    )

    usuarios_por_username = {usuario.username_mrbs: usuario for usuario in usuarios}

    acessos = Acesso.objects.select_related("usuario").filter(
        desc_area="CCS_LAB",
        ent_sai="1",
        data_acesso__isnull=False,
        usuario__esta_ativo=True,
    )
    acessos_por_usuario = defaultdict(list)

    for acesso in acessos:
        username = acesso.usuario.username_mrbs
        if username:
            acessos_por_usuario[username].append(acesso.data_acesso.timestamp())

    faltas = defaultdict(int)

    for agendamento in agendamentos:
        username = agendamento.created_by
        if username not in usuarios_por_username:
            continue

        entrou = any(
            agendamento.start_time <= acesso_timestamp <= agendamento.end_time
            for acesso_timestamp in acessos_por_usuario.get(username, [])
        )
        if not entrou:
            faltas[username] += 1

    resultado = []
    for username, quantidade in faltas.items():
        usuario = usuarios_por_username[username]
        resultado.append(
            {
                "matricula": usuario.matricula,
                "usuario": usuario.nome_usuario,
                "quantidade": quantidade,
            }
        )

    resultado.sort(key=lambda item: item["quantidade"], reverse=True)
    return Response(resultado)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acessos_por_ano_mes(request):
    _, minutos_por_mes = _calcular_tempo_acessos()

    anos_disponiveis = sorted(
        {int(ano_mes[:4]) for ano_mes in minutos_por_mes},
        reverse=True,
    )
    ano_anterior = timezone.localdate().year - 1
    ano_inicial = (
        ano_anterior
        if ano_anterior in anos_disponiveis
        else anos_disponiveis[0] if anos_disponiveis else None
    )

    return Response(
        {
            "anos_disponiveis": anos_disponiveis,
            "ano_inicial": ano_inicial,
            "minutos_por_mes": dict(minutos_por_mes),
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def ranking_usuarios_ativos(request):
    minutos_por_usuario, _ = _calcular_tempo_acessos()
    usuarios = list(
        Usuario.objects.filter(esta_ativo=True)
        .order_by("nome_usuario", "id")
        .values("matricula", "nome_usuario")
    )

    ranking = []
    for usuario in usuarios:
        nome = usuario["nome_usuario"] or usuario["matricula"] or "Sem nome"
        partes_nome = nome.strip().split()
        if not partes_nome:
            nome_formatado = "Sem nome"
        elif len(partes_nome) == 1:
            nome_formatado = partes_nome[0]
        else:
            nome_formatado = f"{partes_nome[0]} {partes_nome[-1]}"

        ranking.append(
            {
                "usuario": nome_formatado,
                "minutos": minutos_por_usuario[usuario["matricula"]],
            }
        )

    ranking.sort(key=lambda item: item["minutos"], reverse=True)
    return Response(ranking[:6], status=status.HTTP_200_OK)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def usuarios_ativos_agora(request):
    hoje = date.today()
    acessos = (
        Acesso.objects.filter(data_acesso__date=hoje, usuario__esta_ativo=True)
        .order_by("usuario_id", "-data_acesso")
        .values("id", "usuario_id", "data_acesso", "desc_evento", "desc_area", "ent_sai")
    )

    ultimos_acessos = _ultimos_acessos_por_usuario(acessos)

    usuarios_ativos_agora = [
        acesso for acesso in ultimos_acessos if acesso["ent_sai"] == "1"
    ]

    return JsonResponse(usuarios_ativos_agora, safe=False)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def ultimos_acessos_24h(request):
    agora = timezone.now()
    vinte_e_quatro_horas_atras = agora - timezone.timedelta(hours=24)

    acessos = (
        Acesso.objects.filter(data_acesso__gte=vinte_e_quatro_horas_atras, usuario__esta_ativo=True)
        .select_related("usuario")
        .order_by("-data_acesso")
        .values("id", "usuario_id", "usuario__nome_usuario", "data_acesso", "desc_evento", "desc_area", "ent_sai")
    )

    resultado = [
        {
            "id": acesso["id"],
            "usuario": acesso["usuario__nome_usuario"] or "Não encontrado",
            "usuario_id": acesso["usuario_id"],
            "data_acesso": acesso["data_acesso"],
            "tipo": "Entrada" if acesso["ent_sai"] == "1" else "Saída",
            "ent_sai": acesso["ent_sai"],
            "porta": acesso["desc_area"],
            "desc_evento": acesso["desc_evento"],
        }
        for acesso in acessos
    ]

    return JsonResponse(resultado, safe=False)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acessos_indevidos(request):
    return buscar_acessos_por_apontamento(request, numero_apontamento=1)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def acesso_inconsistente(request):
    return buscar_acessos_por_apontamento(request, numero_apontamento=2)

def buscar_acessos_por_apontamento(request, numero_apontamento):
    acessos = (
        Acesso.objects.filter(usuario__esta_ativo=True, apontamento=numero_apontamento)
        .select_related("usuario")
        .order_by("-data_acesso")
        .values("id", "usuario_id", "usuario__nome_usuario", "data_acesso", "desc_evento", "desc_area", "ent_sai")
    )
    
    resultado = [
        {
            "id": acesso["id"],
            "usuario": acesso["usuario__nome_usuario"] or "Não encontrado",
            "usuario_id": acesso["usuario_id"],
            "data_acesso": acesso["data_acesso"],
            "porta": acesso["desc_area"],
            "desc_evento": acesso["desc_evento"],
            "ent_sai": acesso["ent_sai"],
        }
        for acesso in acessos
    ]
    
    return JsonResponse(resultado, safe=False)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def analise_acessos(request):
    try:
        data_inicio = (
            date.fromisoformat(request.query_params["data_inicio"])
            if request.query_params.get("data_inicio")
            else None
        )
        data_fim = (
            date.fromisoformat(request.query_params["data_fim"])
            if request.query_params.get("data_fim")
            else None
        )
    except ValueError:
        return Response(
            {"detail": "Informe as datas no formato AAAA-MM-DD."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if data_inicio and data_fim and data_inicio > data_fim:
        return Response(
            {"detail": "A data inicial não pode ser posterior à data final."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    inicio_periodo = (
        timezone.make_aware(datetime.combine(data_inicio, time.min))
        if data_inicio else None
    )
    fim_periodo = (
        timezone.make_aware(datetime.combine(data_fim + timedelta(days=1), time.min))
        if data_fim else None
    )
    minutos_por_porta_categoria = {}
    entradas_abertas = {}

    acessos = (
        Acesso.objects.filter(usuario__esta_ativo=True, ent_sai__in=["0", "1"], data_acesso__isnull=False)
        .order_by("usuario_id", "desc_area", "data_acesso", "id")
        .values("usuario_id", "usuario__categoriaUsuario", "desc_area", "data_acesso", "ent_sai")
        .iterator(chunk_size=2_000)
    )

    for acesso in acessos:
        porta = acesso["desc_area"]
        categoria_original = (acesso["usuario__categoriaUsuario"] or "").strip()
        try:
            categoria_numerica = isfinite(float(categoria_original))
        except ValueError:
            categoria_numerica = False
        categoria = (
            "__sem_categoria__" if not categoria_original
            else "__aluno_numerico__" if categoria_numerica
            else categoria_original
        )
        chave = (acesso["usuario_id"], porta)
        matriz = minutos_por_porta_categoria.setdefault(
            (porta, categoria),
            [[0.0 for _ in range(24)] for _ in range(7)],
        )
        data_acesso = acesso["data_acesso"]

        if acesso["ent_sai"] == "1":
            entradas_abertas.setdefault(chave, data_acesso)
            continue

        entrada = entradas_abertas.pop(chave, None)
        if entrada is None or data_acesso <= entrada:
            continue

        cursor = max(entrada, inicio_periodo) if inicio_periodo else entrada
        fim_intervalo_acesso = min(data_acesso, fim_periodo) if fim_periodo else data_acesso
        while cursor < fim_intervalo_acesso:
            cursor_local = timezone.localtime(cursor)
            proxima_hora_local = cursor_local.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
            fim_intervalo = min(
                fim_intervalo_acesso,
                proxima_hora_local.astimezone(cursor.tzinfo),
            )
            minutos = (fim_intervalo - cursor).total_seconds() / 60
            matriz[cursor_local.weekday()][cursor_local.hour] += minutos
            cursor = fim_intervalo

    dias_semana = [
        "Segunda-feira",
        "Terça-feira",
        "Quarta-feira",
        "Quinta-feira",
        "Sexta-feira",
        "Sábado",
        "Domingo",
    ]
    
    portas_agrupadas = {}
    for (porta, categoria), matriz in minutos_por_porta_categoria.items():
        minutos_porta = portas_agrupadas.setdefault(
            porta,
            {
                "matriz": [[0.0 for _ in range(24)] for _ in range(7)],
                "categorias": [],
            },
        )
        minutos_porta["categorias"].append(
            {
                "categoria": categoria,
                "minutos_por_dia_semana": [
                    [round(minutos, 2) for minutos in horas]
                    for horas in matriz
                ],
                "total_minutos": round(sum(sum(horas) for horas in matriz), 2),
            }
        )
        for dia, horas in enumerate(matriz):
            for hora, minutos in enumerate(horas):
                minutos_porta["matriz"][dia][hora] += minutos

    resultado = {
        "dias_semana": dias_semana,
        "horas": list(range(24)),
        "portas": [
            {
                "porta": porta,
                "categorias": sorted(dados["categorias"], key=lambda item: item["categoria"]),
                "minutos_por_dia_semana": [
                    [round(minutos, 2) for minutos in horas]
                    for horas in dados["matriz"]
                ],
                "total_minutos": round(
                    sum(sum(horas) for horas in dados["matriz"]),
                    2,
                ),
            }
            for porta, dados in sorted(portas_agrupadas.items())
        ],
    }

    return JsonResponse(resultado)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def usuario_sem_acesso_laboratorio(request, hora_inicial, hora_final, categoria_usuario):
    try:
        hora_inicial = datetime.strptime(hora_inicial, "%H:%M").time()
        hora_final = datetime.strptime(hora_final, "%H:%M").time()
    except ValueError:
        return Response(
            {"detail": "Informe as horas no formato HH:MM."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    usuarios_sem_acesso = (
        Usuario.objects.filter(esta_ativo=True, categoriaUsuario=categoria_usuario)
        .exclude(acesso__data_acesso__time__gte=hora_inicial, acesso__data_acesso__time__lte=hora_final)
        .values("matricula", "nome_usuario")
    )           

    resultado = [
        {
            "matricula": usuario["matricula"],
            "usuario": usuario["nome_usuario"] or "Sem nome",
        }
        for usuario in usuarios_sem_acesso
    ]

    return JsonResponse(resultado, safe=False)