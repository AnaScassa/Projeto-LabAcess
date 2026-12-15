from smartcard.views import ( buscar_registro, carregar_acesso, lista_usuarios, mudar_apontamento, receber_resposta, ultima_resposta, 
    status_rpa, status_windows, usuarios_ativos, emails, lista_emails, desativar_email, cadastrar_email, registrar_email, verificar_id, 
    cruzamentos_api, notificacoes_usuario, notificacoes_usuario_stream, agendamentos_nao_utilizados, acessos_agendados, registro_emails,
    listar_erros_rpa, erro_processamento, desativar_usuario, reiniciar_rpa, reiniciar_windows, verificar_permissoes_api, log_off,
    registrar_log_sistema, listar_logs_sistema
)
from smartcard.api import AcessoViewSet, GroupViewSet, UsuarioViewSet, TaskCompleted, ApontamentoViewSet

from django.urls import include, path

from rest_framework import routers


router = routers.DefaultRouter()
router.register(r"groups", GroupViewSet)
router.register(r"acessos", AcessoViewSet)
router.register(r"usuarios", UsuarioViewSet)
router.register(r"processamento", TaskCompleted)
router.register(r"apontamento", ApontamentoViewSet, basename="apontamento")

urlpatterns = [
    path('', include(router.urls)),
    path("upload-xls/", carregar_acesso, name="upload_xls"),
    path("lista-usuarios/", lista_usuarios, name="lista_usuarios"),
    path("alterar-status-usuario/<str:matricula>/", desativar_usuario, name="alterar_status_usuario"),
    path("desativar-apontamento/<int:id>/", mudar_apontamento, name="desativar_apontamento"),
    path("buscar-registro/", buscar_registro, name="buscar_registro"),
    path("usuarios-ativos/", usuarios_ativos, name="usuarios_ativos"),
    path("emails/", emails, name="emails"),
    path("lista-emails/", lista_emails, name="lista_emails"),
    path("registro-emails/", registro_emails, name="registro_emails"),
    path("desativar-emails/<int:id>/", desativar_email, name="desativar_email"),
    path("cadastrar-email/", cadastrar_email, name="cadastrar_email"),
    path("registrar-email/", registrar_email, name="registrar_email"),
    path("receber-resposta/", receber_resposta, name="receber_resposta"),
    path("verificar-id/<int:id>/", verificar_id, name="verificar_id"),
    path("ultima-resposta/", ultima_resposta),
    path("status-rpa/", status_rpa, name="status_rpa"),
    path("reiniciar-rpa/", reiniciar_rpa, name="reiniciar_rpa"),
    path("status-windows/", status_windows, name="status_windows"),
    path("reiniciar-windows/", reiniciar_windows, name="reiniciar_windows"),
    path("erros-rpa/", listar_erros_rpa, name="erros_rpa"),
    path("erro-processamento/", erro_processamento, name="erro_processamento"),
    path("cruzamentos/", cruzamentos_api, name="cruzamentos_api"),
    path("notificacoes/", notificacoes_usuario, name="notificacoes_usuario"),
    path("notificacoes/stream/", notificacoes_usuario_stream, name="notificacoes_usuario_stream"),
    path("agendamentos-nao-utilizados/", agendamentos_nao_utilizados, name="agendamentos_nao_utilizados"),
    path("acessos-agendados/", acessos_agendados, name="acessos_agendados"),
    path("verificar-permissoes/", verificar_permissoes_api, name="verificar_permissoes_api"),
    path("logoff/", log_off, name="log_off"),
    path("registrar-log-sistema/", registrar_log_sistema, name="registrar_log_sistema"),
    path("listar-logs-sistema/", listar_logs_sistema, name="listar_logs_sistema"),
]
