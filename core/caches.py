from django.core.cache import cache
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
import json

from core.models import Tag, UserProfile, Question, Answer, QuestionVote, AnswerVote


class TagCache:
    key = 'popular_tags'
    timeout = 60 * 60 * 4  
    limit = 10

    @classmethod
    def get_popular_tags(cls):
        tags = cache.get(cls.key)
        
        if tags is None:
            tags = cls._generate_popular_tags()
            cache.set(cls.key, tags, cls.timeout)
        
        return tags

    @classmethod
    def _generate_popular_tags(cls):
        three_months_ago = timezone.now() - timedelta(days=90)
        
        popular_tags = Tag.objects.filter(
            questions__created_at__gte=three_months_ago,
            questions__is_active=True
        ).annotate(
            questions_count=Count('questions', filter=Q(questions__created_at__gte=three_months_ago))
        ).order_by('-questions_count')[:cls.limit]
        
        return [{
            'id': tag.id,
            'name': tag.name,
            'questions_count': tag.questions_count
        } for tag in popular_tags]

    @classmethod
    def clear_cache(cls):
        cache.delete(cls.key)


class BestUsersCache:
    key = 'best_users'
    timeout = 60 * 60 * 2  
    limit = 7

    @classmethod
    def get_best_users(cls):
        users = cache.get(cls.key)
        
        if users is None:
            users = cls._generate_best_users()
            cache.set(cls.key, users, cls.timeout)
        
        return users

    @classmethod
    def _generate_best_users(cls):
        one_week_ago = timezone.now() - timedelta(days=7)
        
        users = UserProfile.objects.filter(
            Q(questions__created_at__gte=one_week_ago, questions__is_active=True) |
            Q(answers__created_at__gte=one_week_ago, answers__is_active=True)
        ).distinct()
        
        users_with_score = []
        for user in users:
            question_votes = QuestionVote.objects.filter(
                question__author=user,
                question__created_at__gte=one_week_ago,
                question__is_active=True,
                is_active=True
            ).aggregate(
                upvotes=Count('id', filter=Q(is_negative=False)),
                downvotes=Count('id', filter=Q(is_negative=True))
            )
            
            answer_votes = AnswerVote.objects.filter(
                answer__author=user,
                answer__created_at__gte=one_week_ago,
                answer__is_active=True,
                is_active=True
            ).aggregate(
                upvotes=Count('id', filter=Q(is_negative=False)),
                downvotes=Count('id', filter=Q(is_negative=True))
            )
            
            total_upvotes = (question_votes['upvotes'] or 0) + (answer_votes['upvotes'] or 0)
            total_downvotes = (question_votes['downvotes'] or 0) + (answer_votes['downvotes'] or 0)
            
            score = total_upvotes - total_downvotes
            
            if score > 0:  
                users_with_score.append({
                    'user': user,
                    'score': score
                })
        
        users_with_score.sort(key=lambda x: x['score'], reverse=True)
        
        return [{
            'id': item['user'].id,
            'username': item['user'].username,
            'score': item['score']
        } for item in users_with_score[:cls.limit]]

    @classmethod
    def clear_cache(cls):
        cache.delete(cls.key)


class SiteCache:
    
    @classmethod
    def get_sidebar_data(cls):
        return {
            'popular_tags': TagCache.get_popular_tags(),
            'best_users': BestUsersCache.get_best_users()
        }
    
    @classmethod
    def refresh_all_caches(cls):
        TagCache.clear_cache()
        BestUsersCache.clear_cache()
        
        TagCache.get_popular_tags()
        BestUsersCache.get_best_users()
        
        return True