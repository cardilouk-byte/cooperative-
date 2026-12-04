import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .engine import handle_webhook


@require_POST
def webhook(request, provider_code: str):
    """Endpoint webhook : signature verifiee obligatoirement dans handle_webhook."""
    raw = request.body
    signature = request.headers.get('X-Signature', '')
    try:
        payload = json.loads(raw or b'{}')
    except json.JSONDecodeError:
        return JsonResponse({'error': 'invalid json'}, status=400)
    event = handle_webhook(provider_code.upper(), raw, signature, payload)
    return JsonResponse({'ok': event.signature_valid and event.processed})
