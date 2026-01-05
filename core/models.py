from django.db import models
from django.contrib.auth.models import AbstractUser
from django.db.models import Sum, Count, Q


class UserProfile(AbstractUser):
    
    LIMIT_BEST_USER = 5
    
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        
    def __str__(self):
        return self.username 
    
    def reputation(self):
        from django.db.models import Q, Count
        
        # Более лаконичный вариант
        question_votes = self.questions.aggregate(
            up=Count('q_votes', filter=Q(q_votes__is_active=True, q_votes__is_negative=False)),
            down=Count('q_votes', filter=Q(q_votes__is_active=True, q_votes__is_negative=True))
        )
        
        answer_votes = self.answers.aggregate(
            up=Count('a_votes', filter=Q(a_votes__is_active=True, a_votes__is_negative=False)),
            down=Count('a_votes', filter=Q(a_votes__is_active=True, a_votes__is_negative=True))
        )
        
        return (question_votes['up'] - question_votes['down']) + \
               (answer_votes['up'] - answer_votes['down'])

    @classmethod
    def get_best_members(cls, limit=LIMIT_BEST_USER):
        # Сложный запрос для подсчета репутации через аннотацию
        from django.db.models import Q
        
        return cls.objects.annotate(
            question_upvotes=Count('questions__q_votes', 
                                 filter=Q(questions__q_votes__is_active=True, 
                                         questions__q_votes__is_negative=False)),
            question_downvotes=Count('questions__q_votes', 
                                   filter=Q(questions__q_votes__is_active=True, 
                                           questions__q_votes__is_negative=True)),
            answer_upvotes=Count('answers__a_votes', 
                               filter=Q(answers__a_votes__is_active=True, 
                                       answers__a_votes__is_negative=False)),
            answer_downvotes=Count('answers__a_votes', 
                                 filter=Q(answers__a_votes__is_active=True, 
                                         answers__a_votes__is_negative=True)),
            total_reputation=(
                models.F('question_upvotes') - models.F('question_downvotes') +
                models.F('answer_upvotes') - models.F('answer_downvotes')
            )
        ).order_by('-total_reputation')[:limit]
    
    def questions_count(self):
        return self.questions.filter(is_active=True).count()
    
    def answers_count(self):
        return self.answers.filter(is_active=True).count()
    
    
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
    
    @property
    def votes(self):
        """Вычисляемое свойство для количества голосов"""
        positive = self.q_votes.filter(is_active=True, is_negative=False).count()
        negative = self.q_votes.filter(is_active=True, is_negative=True).count()
        return positive - negative
    
    @property
    def upvotes_count(self):
        """Количество положительных голосов"""
        return self.q_votes.filter(is_active=True, is_negative=False).count()
    
    @property
    def downvotes_count(self):
        """Количество отрицательных голосов"""
        return self.q_votes.filter(is_active=True, is_negative=True).count()
    
    def upvote(self, user):
        """Более эффективный метод upvote"""
        vote, created = QuestionVote.objects.get_or_create(
            user=user,
            question=self,
            defaults={'is_negative': False, 'is_active': True}
        )
        
        if not created:
            # Если голос уже существует
            if vote.is_negative:
                vote.is_negative = False
                vote.is_active = True
                vote.save()
            elif vote.is_active:
                # Отменить голос если уже upvote
                vote.is_active = False
                vote.save()
            else:
                # Восстановить голос
                vote.is_negative = False
                vote.is_active = True
                vote.save()
        
        return vote
    
    def downvote(self, user):
        """Более эффективный метод downvote"""
        vote, created = QuestionVote.objects.get_or_create(
            user=user,
            question=self,
            defaults={'is_negative': True, 'is_active': True}
        )
        
        if not created:
            # Если голос уже существует
            if not vote.is_negative:
                vote.is_negative = True
                vote.is_active = True
                vote.save()
            elif vote.is_active:
                # Отменить голос если уже downvote
                vote.is_active = False
                vote.save()
            else:
                # Восстановить голос
                vote.is_negative = True
                vote.is_active = True
                vote.save()
        
        return vote
    
    def toggle_vote(self, user, vote_type):
        """Улучшенный toggle_vote с более четкой логикой"""
        # vote_type: True для downvote, False для upvote
        try:
            vote = QuestionVote.objects.get(user=user, question=self)
            
            if vote.is_active and vote.is_negative == vote_type:
                # Отменить текущий голос
                vote.is_active = False
            else:
                # Изменить на противоположный или новый тип
                vote.is_negative = vote_type
                vote.is_active = True
            
            vote.save()
            return vote if vote.is_active else None
            
        except QuestionVote.DoesNotExist:
            # Создать новый голос
            return QuestionVote.objects.create(
                user=user,
                question=self,
                is_negative=vote_type,
                is_active=True
            )
    
    def has_user_voted(self, user):
        """Определить, как проголосовал пользователь"""
        try:
            vote = QuestionVote.objects.get(
                user=user, 
                question=self, 
                is_active=True
            )
            return 'down' if vote.is_negative else 'up'
        except QuestionVote.DoesNotExist:
            return None
        except QuestionVote.MultipleObjectsReturned:
            return None
    
    def get_user_vote_status(self, user):
        """Получить статус голоса пользователя для этого вопроса"""
        if not user.is_authenticated:
            return None
            
        try:
            vote = self.q_votes.get(user=user, is_active=True)  # Исправлено: q_votes вместо a_votes
            return 'down' if vote.is_negative else 'up'
        except QuestionVote.DoesNotExist:
            return None

    def get_vote_data(self, user=None):
        """Получить данные о голосах для AJAX"""
        data = {
            'total_votes': self.votes,
            'upvotes': self.upvotes_count,
            'downvotes': self.downvotes_count,
        }
        
        if user and user.is_authenticated:
            user_vote = self.get_user_vote_status(user)
            data.update({
                'user_vote': user_vote,
                'has_voted': user_vote is not None
            })
        
        return data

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
        
        questions = cls.objects.filter(is_active=True).select_related('author').prefetch_related('tags')
        questions_list = list(questions)
        
        questions_list.sort(key=lambda q: q.votes, reverse=True)
        questions_list.sort(key=lambda q: (q.votes, q.answers.filter(is_active=True).count()), reverse=True)
        
        if limit:
            return questions_list[:limit]
        return questions_list
    
    @classmethod
    def get_questions_for_tag(cls, tag_name):
        return cls.objects.filter(
            tags__name=tag_name,
            is_active=True
        ).select_related('author').prefetch_related('tags')


class QuestionVote(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='q_votes')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='q_votes')
    is_negative = models.BooleanField(null=True, blank=False)
    
    class Meta:
        verbose_name = 'QuestionVote'
        verbose_name_plural = 'QuestionVotes'
        unique_together = ['user', 'question']

    def __str__(self):
        vote_type = "Downvote" if self.is_negative else "Upvote"
        status = "Active" if self.is_active else "Inactive"
        return f"{vote_type} by {self.user.username} on '{self.question.title}' ({status})"
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)  


class Answer(models.Model):
    content = models.TextField()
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
    
    
    @property
    def votes(self):
        """Вычисляемое свойство для количества голосов"""
        positive = self.a_votes.filter(is_active=True, is_negative=False).count()
        negative = self.a_votes.filter(is_active=True, is_negative=True).count()
        return positive - negative
    
    @property
    def upvotes_count(self):
        """Количество положительных голосов"""
        return self.a_votes.filter(is_active=True, is_negative=False).count()
    
    @property
    def downvotes_count(self):
        """Количество отрицательных голосов"""
        return self.a_votes.filter(is_active=True, is_negative=True).count()
    
    def upvote(self, user):
        """Согласованный метод upvote"""
        vote, created = AnswerVote.objects.get_or_create(
            user=user,
            answer=self,
            defaults={'is_negative': False, 'is_active': True}
        )
        
        if not created:
            # Если голос уже существует
            if vote.is_negative:
                vote.is_negative = False
                vote.is_active = True
                vote.save()
            elif vote.is_active:
                # Отменить голос если уже upvote
                vote.is_active = False
                vote.save()
            else:
                # Восстановить голос
                vote.is_negative = False
                vote.is_active = True
                vote.save()
        
        return vote
    
    def downvote(self, user):
        """Согласованный метод downvote"""
        vote, created = AnswerVote.objects.get_or_create(
            user=user,
            answer=self,
            defaults={'is_negative': True, 'is_active': True}
        )
        
        if not created:
            # Если голос уже существует
            if not vote.is_negative:
                vote.is_negative = True
                vote.is_active = True
                vote.save()
            elif vote.is_active:
                # Отменить голос если уже downvote
                vote.is_active = False
                vote.save()
            else:
                # Восстановить голос
                vote.is_negative = True
                vote.is_active = True
                vote.save()
        
        return vote
    
    def toggle_vote(self, user, vote_type):
        try:
            vote = AnswerVote.objects.get(user=user, answer=self)
            if vote.is_negative == vote_type:
                vote.is_active = False
                vote.save()
                return None
            else:
                vote.is_negative = vote_type
                vote.is_active = True
                vote.save()
                return vote
        except AnswerVote.DoesNotExist:
            return AnswerVote.objects.create(
                user=user,
                answer=self,
                is_negative=vote_type,
                is_active=True
            )

    def has_user_voted(self, user):
        try:
            vote = AnswerVote.objects.get(user=user, answer=self, is_active=True)
            return 'up' if not vote.is_negative else 'down'
        except AnswerVote.DoesNotExist:
            return None

    def mark_as_correct(self):
        self.is_correct = True
        self.save()
    
    def unmark_as_correct(self):
        self.is_correct = False
        self.save()

    def get_user_vote_status(self, user):
        """Получить статус голоса пользователя для этого ответа"""
        if not user.is_authenticated:
            return None
            
        try:
            vote = self.a_votes.get(user=user, is_active=True)
            return 'down' if vote.is_negative else 'up'
        except AnswerVote.DoesNotExist:
            return None

    def get_vote_data(self, user=None):
        """Получить данные о голосах для AJAX"""
        data = {
            'total_votes': self.votes,
            'upvotes': self.upvotes_count,
            'downvotes': self.downvotes_count,
        }
        
        if user and user.is_authenticated:
            user_vote = self.get_user_vote_status(user)
            data.update({
                'user_vote': user_vote,
                'has_voted': user_vote is not None
            })
        
        return data

    @classmethod
    def get_answers_for_question(cls, question_id):
        """Получить ответы для вопроса с сортировкой"""
        answers = cls.objects.filter(
            question_id=question_id,
            is_active=True
        ).select_related('author')
        
        answers_list = list(answers)
        
        answers_list.sort(key=lambda a: (
            -a.is_correct,  # Правильные ответы первыми (True = -1, False = 0)
            a.votes,        # По голосам (больше - выше)
            a.created_at    # По дате (старые - ниже)
        ), reverse=True)
        
        return answers_list
    
class AnswerVote(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='a_votes')
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, related_name='a_votes')
    is_negative = models.BooleanField(null=True, blank=False)
    
    class Meta:
        verbose_name = 'AnswerVote'
        verbose_name_plural = 'AnswerVotes'
        unique_together = ['user', 'answer']
    
    def __str__(self):
        vote_type = "Downvote" if self.is_negative else "Upvote"
        status = "Active" if self.is_active else "Inactive"
        return f"{vote_type} by {self.user.username} on answer #{self.answer.id} ({status})"
        
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)  
