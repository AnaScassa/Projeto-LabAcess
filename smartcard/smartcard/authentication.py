from rest_framework.authentication import BaseAuthentication


class TraefikCertificateUser:
    is_authenticated = True
    is_anonymous = False
    is_active = True
    is_staff = False
    is_superuser = False
    id = None
    pk = None
    username = "Traefik client certificate"


class TraefikClientCertificateAuthentication(BaseAuthentication):
    def authenticate(self, request):
        certificate = request.META.get("HTTP_X_FORWARDED_TLS_CLIENT_CERT")
        if not certificate or not certificate.strip():
            return None

        return TraefikCertificateUser(), certificate
