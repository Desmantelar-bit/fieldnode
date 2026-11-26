from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api_tcc.services.time_service import temporal_status


class LocalTimeView(APIView):
    """Referenciamento temporal local; nao e bypass de autenticacao."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(temporal_status())
