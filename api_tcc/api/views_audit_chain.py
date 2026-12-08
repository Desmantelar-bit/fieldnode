from rest_framework.response import Response
from rest_framework.views import APIView

from api_tcc.models import AuditChainAnchor
from api_tcc.permissions import IsAuthenticatedOrPublicDemo
from api_tcc.services.chain import verify_anchor, verify_chain


class AuditChainProofView(APIView):
    permission_classes = [IsAuthenticatedOrPublicDemo]

    def get(self, request):
        result = verify_chain()
        result["anchors"] = [{"node_id": item.node_id, "seq": item.seq, "hash": item.chain_hash, "valid": verify_anchor(item), "external_reference": item.external_reference} for item in AuditChainAnchor.objects.order_by("-anchored_at")[:20]]
        return Response(result, status=200 if result["valid"] else 409)
