from rest_framework.permissions import IsAdminUser, IsAuthenticated
from smartcard.models import PermissoesSistema




class IsSmartcardUser(IsAuthenticated):
    """
    Permissão personalizada para verificar se o usuário é um usuário do Smartcard.
    """

    def has_permission(self, request, view):
        # Verifica se o usuário está autenticado e se possui a permissão 'smartcard_user'
        return super().has_permission(request, view)  and self.has_group_permission(self, request, view)
    def has_group_permission(self, request, view):
        permissoes = PermissoesSistema.objects.filter(id_usuario=request.user.id)
        return permissoes.exists() and permissoes.first().is_authorized
    
class IsSmartcardAdmin(IsAdminUser):
    """
    Permissão personalizada para verificar se o usuário é um administrador do Smartcard.
    """

    def has_permission(self, request, view):
        # Verifica se o usuário está autenticado e se possui a permissão 'smartcard_admin'
        return super().has_permission(request, view) and request.user.is_sm
    def has_admin_permission(self, request, view):
        permissoes = PermissoesSistema.objects.filter(id_usuario=request.user.id)
        return permissoes.exists() and permissoes.first().is_authorized 