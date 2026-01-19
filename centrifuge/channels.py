import re
import time
import logging
from urllib.parse import urljoin
import json

import jwt
from django.conf import settings
from cent import Client


logger = logging.getLogger(__name__)


def connect_to_centrifuge():
    if not settings.CENTRIFUGE_ENABLED:
        logger.warning('Centrifuge is disabled in settings')
        return None
    
    url = settings.CENTRIFUGE_HOST
    if url is None:
        logger.error('CENTRIFUGE_HOST is not configured')
        return None
    if url[-1] != '/':
        url += '/'
    url += 'api'

    api_key = settings.CENTRIFUGE_API_KEY
    timeout = settings.CENTRIFUGE_TIMEOUT
    
    try:
        client = Client(url, api_key=api_key, timeout=timeout)
        client.info()
        logger.info(f'Successfully connected to Centrifuge at {url}')
        return client
    except Exception as e:
        logger.error(f'Failed to connect to Centrifuge: {e}')
        return None


class BaseChannel(object):
    channel = None
    permissions = []

    SECRET = settings.CENTRIFUGE_SECRET
    EXPIRE = settings.CENTRIFUGE_TOKEN_EXPIRE

    def __init__(self, channel=None, centrifuge=None, channel_match=None):
        self.channel = channel
        self.centrifuge = centrifuge

    def get_channel(self, *args, **kwargs):
        return self.channel

    def get_token(self, channel, user):
        if not self.SECRET:
            raise ValueError('CENTRIFUGE_SECRET is not configured')
        
        expire = int(time.time()) + self.EXPIRE
        return jwt.encode({
            'sub': str(user.pk) if user else '',
            'channel': channel,
            'exp': expire
        }, self.SECRET, algorithm="HS256")

    def get_centrifuge(self):
        if not settings.CENTRIFUGE_ENABLED:
            return None
            
        if self.centrifuge is None:
            self.centrifuge = connect_to_centrifuge()
        return self.centrifuge

    def publish(self, channel, data):
        """Публикация сообщения в канал"""
        if not settings.CENTRIFUGE_ENABLED:
            logger.warning(f'Centrifuge is disabled, not publishing to {channel}')
            return False
            
        centrifuge = self.get_centrifuge()
        if not centrifuge:
            logger.error('Cannot publish: Centrifuge client is not available')
            return False
        
        try:
            logger.debug(f'Publishing to {channel}: {data}')
            
            if hasattr(data, '__dict__'):
                data = data.__dict__
            
            json_data = json.dumps(data, default=str)
            
            response = centrifuge.publish(channel, json_data)
            logger.info(f'Successfully published to {channel}, response: {response}')
            return True
        except Exception as e:
            logger.error(f'Failed to publish to {channel}: {e}')
            return False

    @classmethod
    def get_channel_instance(cls, channel=None, centrifuge=None):
        if not channel:
            return None
            
        match = re.match(cls.channel_pattern, channel)
        if match:
            return cls(channel, centrifuge, match)
        return None