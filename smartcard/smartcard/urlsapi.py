from django.urls import include, path
from rest_framework import routers

from smartcard.api import (
    AcessoViewSet,
    ApontamentoViewSet,
    GroupViewSet,
    TaskCompleted,
    UsuarioViewSet,
)
from smartcard.views import (
    agendamentos_nao_utilizados,
    acessos_agendados,
    acessos_por_ano_mes,
    analise_acessos,
    buscar_registro,
    cadastrar_email,
    carregar_acesso,
    cruzamentos_api,
    desativar_email,
    desativar_usuario,
    emails,
    erro_processamento,
    listar_erros_rpa,
    listar_logs_sistema,
    lista_emails,
    lista_usuarios,
    log_off,
    alterar_apontamento_porta,
    listar_configuracao_portas,
    mudar_apontamento,
    notificacoes_usuario,
    notificacoes_usuario_stream,
    receber_resposta,
    registrar_email,
    registrar_log_sistema,
    registro_emails,
    ranking_usuarios_ativos,
    reiniciar_rpa,
    reiniciar_windows,
    status_rpa,
    status_windows,
    ultima_resposta,
    ultimos_acessos_24h,
    acessos_indevidos,
    acesso_inconsistente,
    usuarios_ativos,
    usuarios_ativos_por_porta,
    verificar_id,
    verificar_permissoes_api,
    usuario_sem_acesso_laboratorio,
)


router = routers.DefaultRouter()
router.register(r"groups", GroupViewSet)
router.register(r"acessos", AcessoViewSet)
router.register(r"usuarios", UsuarioViewSet)
router.register(r"processamento", TaskCompleted)
router.register(r"apontamento", ApontamentoViewSet, basename="apontamento")


urlpatterns = [
    path("", include(router.urls)),

    # Upload, usuários e acessos
    path("upload-xls/", carregar_acesso, name="upload_xls"),
    path("lista-usuarios/", lista_usuarios, name="lista_usuarios"),
    path("alterar-status-usuario/<str:matricula>/", desativar_usuario, name="alterar_status_usuario"),
    path("desativar-apontamento/<int:id>/", mudar_apontamento, name="desativar_apontamento"),
    path("buscar-registro/", buscar_registro, name="buscar_registro"),
    path("usuarios-ativos/", usuarios_ativos, name="usuarios_ativos"),
    path("usuarios-ativos-por-porta/", usuarios_ativos_por_porta, name="usuarios_ativos_por_porta"),
    path("ultimos-acessos-24h/", ultimos_acessos_24h, name="ultimos_acessos_24h"),
    path("acessos-indevidos/", acessos_indevidos, name="acessos_indevidos"),
    path("acessos-inconsistentes/", acesso_inconsistente, name="acesso_inconsistente"),
    path("analise-acessos/", analise_acessos, name="analise_acessos"),
    path("portas/", listar_configuracao_portas, name="listar_configuracao_portas"),
    path("portas/<str:porta>/apontamento/", alterar_apontamento_porta, name="alterar_apontamento_porta"),
    path("ranking-usuarios-ativos/", ranking_usuarios_ativos, name="ranking_usuarios_ativos"),
    path("cruzamentos/", cruzamentos_api, name="cruzamentos_api"),
    path("agendamentos-nao-utilizados/", agendamentos_nao_utilizados, name="agendamentos_nao_utilizados"),
    path("acessos-agendados/", acessos_agendados, name="acessos_agendados"),
    path("acessos-por-ano-mes/", acessos_por_ano_mes, name="acessos_por_ano_mes"),
    path("usuario-sem-acesso-laboratorio/", usuario_sem_acesso_laboratorio, name="usuario_sem_acesso_laboratorio"),

    # E-mails
    path("emails/", emails, name="emails"),
    path("lista-emails/", lista_emails, name="lista_emails"),
    path("registro-emails/", registro_emails, name="registro_emails"),
    path("desativar-emails/<int:id>/", desativar_email, name="desativar_email"),
    path("cadastrar-email/", cadastrar_email, name="cadastrar_email"),
    path("registrar-email/", registrar_email, name="registrar_email"),

    # Processamentos e RPA
    path("verificar-id/<int:id>/", verificar_id, name="verificar_id"),
    path("receber-resposta/", receber_resposta, name="receber_resposta"),
    path("ultima-resposta/", ultima_resposta),
    path("status-rpa/", status_rpa, name="status_rpa"),
    path("reiniciar-rpa/", reiniciar_rpa, name="reiniciar_rpa"),
    path("erros-rpa/", listar_erros_rpa, name="erros_rpa"),
    path("erro-processamento/", erro_processamento, name="erro_processamento"),

    # Windows
    path("status-windows/", status_windows, name="status_windows"),
    path("reiniciar-windows/", reiniciar_windows, name="reiniciar_windows"),

    # Notificações, permissões e logs
    path("notificacoes/", notificacoes_usuario, name="notificacoes_usuario"),
    path("notificacoes/stream/", notificacoes_usuario_stream, name="notificacoes_usuario_stream"),
    path("verificar-permissoes/", verificar_permissoes_api, name="verificar_permissoes_api"),
    path("logoff/", log_off, name="log_off"),
    path("registrar-log-sistema/", registrar_log_sistema, name="registrar_log_sistema"),
    path("listar-logs-sistema/", listar_logs_sistema, name="listar_logs_sistema"),
]
