from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings
from django.http import HttpResponseRedirect


class ExistingUserSocialAccountAdapter(DefaultSocialAccountAdapter):
    def is_open_for_signup(self, request, sociallogin):
        raise ImmediateHttpResponse(
            HttpResponseRedirect(
                f"{settings.GOOGLE_LOGIN_ERROR_URL}?google_error=invalid_credentials"
            )
        )
