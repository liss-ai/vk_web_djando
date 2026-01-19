import logging
import json
from centrifuge.channels import BaseChannel

logger = logging.getLogger(__name__)


class QuestionChannel(BaseChannel):
    channel_pattern = r'^questions#(\d+)$'
    
    def __init__(self, channel=None, centrifuge=None, channel_match=None):
        super().__init__(channel, centrifuge, channel_match)
        self.question_id = int(channel_match.group(1)) if channel_match else None
    
    def get_channel(self, question_id):
        return f'questions#{question_id}'
    
    def publish_new_answer(self, question_id, answer_data):
        """Опубликовать новое сообщение о новом ответе"""
        channel = self.get_channel(question_id)
        
        message = {
            'type': 'new_answer',
            'data': answer_data,
            'timestamp': time.time()
        }
        
        if isinstance(answer_data, dict) and 'author' in answer_data:
            author = answer_data['author']
            if hasattr(author, 'id'):
                answer_data['author'] = {
                    'id': author.id,
                    'username': author.username,
                    'avatar_url': author.avatar.url if author.avatar else None
                }
        
        return self.publish(channel, message)


def get_question_channel():
    return QuestionChannel()


def notify_new_answer(answer):
    """Вспомогательная функция для отправки уведомления о новом ответе"""
    if not answer or not answer.question:
        logger.error('Invalid answer object for notification')
        return False
    
    try:
        from django.conf import settings
        if not settings.CENTRIFUGE_ENABLED:
            logger.debug('Centrifuge disabled, skipping notification')
            return False
        
        channel = get_question_channel()
        
        answer_data = {
            'id': answer.id,
            'content': answer.content[:500],  
            'author': {
                'id': answer.author.id,
                'username': answer.author.username,
                'avatar_url': answer.author.avatar.url if answer.author.avatar else None
            },
            'created_at': answer.created_at.isoformat(),
            'question_id': answer.question.id,
            'votes': answer.votes,
            'is_correct': answer.is_correct
        }
        
        return channel.publish_new_answer(answer.question.id, answer_data)
        
    except Exception as e:
        logger.error(f'Error in notify_new_answer: {e}')
        return False