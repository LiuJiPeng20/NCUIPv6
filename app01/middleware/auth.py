from django.utils.deprecation import MiddlewareMixin
from django.shortcuts import HttpResponse, redirect


class AuthMiddleware(MiddlewareMixin):
    """Authentication middleware"""

    def process_request(self, request):
        # Exclude pages that don't require login
        if request.path_info in ["/login/", "/image/code/", "/api/kea/callback/", "/api/kea/test/", "/api/acl/callback/", "/api/ipv6/config/callback/"]:
            return

        # Check session for authentication
        admin_info = request.session.get("info")
        user_info = request.session.get("user_info")

        if admin_info or user_info:
            return

        # Redirect to login if not authenticated
        return redirect('/login/')
