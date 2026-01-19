import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
from django.contrib.auth.decorators import login_required
from django.conf import settings

from centrifuge.channels import BaseChannel


class CentrifugeTokenView(View):
    """View для получения токена для подключения к Centrifugo"""
    
    @method_decorator(csrf_exempt)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def post(self, request):
        if not settings.CENTRIFUGE_ENABLED:
            return JsonResponse({
                'error': 'Centrifuge is disabled'
            }, status=503)
        
        try:
            data = json.loads(request.body)
            channel = data.get('channel')
            
            if not channel:
                return JsonResponse({
                    'error': 'Channel is required'
                }, status=400)
            
            # Проверяем, что канал соответствует паттерну questions#
            import re
            if not re.match(r'^questions#\d+$', channel):
                return JsonResponse({
                    'error': 'Invalid channel format. Must be like "questions#123"'
                }, status=400)
            
            # Проверяем авторизацию
            if not request.user.is_authenticated:
                return JsonResponse({
                    'error': 'Authentication required'
                }, status=401)
            
            # Проверяем, что пользователь имеет доступ к этому каналу
            # (можно добавить дополнительную логику проверки)
            
            # Генерируем токен
            base_channel = BaseChannel()
            try:
                token = base_channel.get_token(channel, request.user)
            except ValueError as e:
                return JsonResponse({
                    'error': str(e)
                }, status=500)
            
            # Определяем WebSocket URL
            ws_url = None
            if settings.CENTRIFUGE_HOST:
                # Преобразуем HTTP URL в WebSocket URL
                host = settings.CENTRIFUGE_HOST
                if host.startswith('http://'):
                    ws_url = host.replace('http://', 'ws://')
                elif host.startswith('https://'):
                    ws_url = host.replace('https://', 'wss://')
                else:
                    ws_url = f'ws://{host}'
                
                # Добавляем путь к WebSocket endpoint
                ws_url = ws_url.rstrip('/') + '/connection/websocket'
            
            return JsonResponse({
                'token': token,
                'ws_url': ws_url,
                'channel': channel,
                'expires_in': settings.CENTRIFUGE_TOKEN_EXPIRE
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'error': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'error': str(e)
            }, status=500)