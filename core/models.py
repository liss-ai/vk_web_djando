from django.db import models
from django.contrib.auth.models import AbstractUser

from django.db.models import Sum, Count


class UserProfile(AbstractUser):
    
    LIMIT_BEST_USER = 5
    
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        
    def __str__(self):
        return self.username 
    
    def reputation(self):
        question_votes = self.questions.aggregate(total=models.Sum('votes'))['total'] or 0
        answer_votes = self.answers.aggregate(total=models.Sum('votes'))['total'] or 0
        return question_votes + answer_votes
    
    def questions_count(self):
        return self.questions.filter(is_active=True).count()
    
    def answers_count(self):
        return self.answers.filter(is_active=True).count()
    
    @classmethod
    def get_best_members(cls, limit=LIMIT_BEST_USER):
        return cls.objects.annotate(
                    total_reputation=Sum('questions__votes') + Sum('answers__votes')
                    ).order_by('-total_reputation')[:limit]
    
    
class Tag(models.Model):
    
    LIMIT_POP_TAGS = 7
    
    name = models.CharField(max_length=50, unique=True)
    
    class Meta:
        verbose_name = 'Tag'
        verbose_name_plural = 'Tags'
        
    def __str__(self):
        return self.name
    
    
    def questions_count(self):
        return self.questions.filter(is_active=True).count()
    
    @classmethod
    def get_popular_tags(cls, limit=LIMIT_POP_TAGS):
        
        return cls.objects.annotate(
            questions_count=Count('questions')
        ).order_by('-questions_count', 'name')[:limit]
    


class Question(models.Model):
    
    LIMIT_QUESTIONS = 100
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    votes = models.IntegerField(default=0)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    author = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='questions')
    tags = models.ManyToManyField(Tag, related_name='questions', blank=True)
    
    class Meta:
        verbose_name = 'Question'
        verbose_name_plural = 'Questions'
        ordering = ['-created_at'] 
        
    def __str__(self):
        return self.title
    
    def upvote(self, user):
        self.votes += 1
        self.save()
    
    def downvote(self, user):
        self.votes -= 1
        self.save()
    
    @classmethod
    def get_question_by_id(cls, question_id):
        try:
            return cls.objects.get(id=question_id, is_active=True)
        except cls.DoesNotExist:
            return None
        
    @classmethod
    def get_new_questions(cls, limit=LIMIT_QUESTIONS):
        queryset = cls.objects.filter(is_active=True).select_related('author').prefetch_related('tags')
        if limit:
            return queryset[:limit]
        return queryset
    
    @classmethod
    def get_hot_questions(cls, limit=LIMIT_QUESTIONS):
        queryset = cls.objects.filter(is_active=True).annotate(
            answers_count=Count('answers')
        ).select_related('author').prefetch_related('tags').order_by('-votes', '-answers_count', '-created_at')
        
        if limit:
            return queryset[:limit]
        return queryset
    
    @classmethod
    def get_questions_for_tag(cls, tag_name):
        return cls.objects.filter(
            tags__name=tag_name,
            is_active=True
        ).select_related('author').prefetch_related('tags')
        

class Answer(models.Model):
    content = models.TextField()
    votes = models.IntegerField(default=0)
    is_correct = models.BooleanField(default=False)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='answers')
    author = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='answers')
    
    class Meta:
        verbose_name = 'Answer'
        verbose_name_plural = 'Answers'
        
    def __str__(self):
        return f"Answer to '{self.question.title}' by {self.author.username}"
    
    def upvote(self, user):
        self.votes += 1
        self.save()
    
    def downvote(self, user):
        self.votes -= 1
        self.save()
    
    def mark_as_correct(self):
        self.is_correct = True
        self.save()
    
    def unmark_as_correct(self):
        self.is_correct = False
        self.save()
    
    @classmethod
    def get_answers_for_question(cls, question_id):
        return cls.objects.filter(
            question_id=question_id,
            is_active=True
        ).select_related('author').order_by('-is_correct', '-votes', 'created_at')