from django.core.management.base import BaseCommand
from core.models import Question, UserProfile, Answer, Tag, QuestionVote, AnswerVote
import random
from django.contrib.auth.hashers import make_password
from django.db import transaction

FAKE_QUESTION_CONTENT = """
Lorem ipsum dolor sit amet consectetur adipisicing elit. Ab reiciendis
architecto temporibus exercitationem error dolores nihil cumque unde 
iste eos! Maiores iste voluptatem quia tempore ullam accusantium est,
provident odit?
"""

FAKE_ANSWER_CONTENT = """
Lorem ipsum dolor sit amet consectetur adipisicing elit. Ab reiciendis
architecto temporibus exercitationem error dolores nihil cumque unde 
iste eos! Maiores iste voluptatem quia tempore ullam accusantium est,
provident odit?
"""

class Command(BaseCommand):
    help = 'Fill database with test data'
    
    def add_arguments(self, parser):
        parser.add_argument('ratio', type=int, help='Ratio for generating data', default=100)
    
    @transaction.atomic
    def handle(self, *args, **options):
        ratio = options['ratio']
        
        self.stdout.write(f"Generating test data with ratio: {ratio}")
        
        # Удаляем старые тестовые данные (опционально)
        self.clean_old_data()
        
        self.create_users(max(10, ratio // 10))
        self.create_tags(max(10, ratio // 10))
        self.create_questions(max(20, ratio))
        self.create_answers(max(100, ratio * 5))
        self.create_votes(max(200, ratio * 10))
        
        self.stdout.write(self.style.SUCCESS('Database filled successfully!'))
    
    def clean_old_data(self):
        """Удаляем старые тестовые данные"""
        # Удаляем только тестовых пользователей (не суперпользователей)
        test_users = UserProfile.objects.filter(username__startswith='user_')
        test_users_count = test_users.count()
        test_users.delete()
        if test_users_count > 0:
            self.stdout.write(f"Deleted {test_users_count} test users")
        
        # Удаляем тестовые теги
        test_tags = Tag.objects.filter(name__startswith='tag_')
        test_tags_count = test_tags.count()
        test_tags.delete()
        if test_tags_count > 0:
            self.stdout.write(f"Deleted {test_tags_count} test tags")
        
        # Удаляем голосования
        QuestionVote.objects.all().delete()
        AnswerVote.objects.all().delete()
        self.stdout.write("Cleared all votes")
    
    def create_users(self, count):
        """Создание пользователей"""
        existing_count = UserProfile.objects.filter(username__startswith='user_').count()
        
        if count <= 0:
            self.stdout.write("No users to create")
            return
        
        users = []
        for i in range(count):
            username = f'user_{existing_count + i + 1}'
            email = f'{username}@example.com'
            
            user = UserProfile(
                username=username,
                email=email,
                first_name=f'FirstName_{i}',
                last_name=f'LastName_{i}'
            )
            user.set_password('testpassword123')
            users.append(user)
        
        if users:
            UserProfile.objects.bulk_create(users)
            self.stdout.write(self.style.SUCCESS(f"Created {len(users)} users"))
        else:
            self.stdout.write("No new users created")
    
    def create_tags(self, count):
        """Создание тегов"""
        existing_count = Tag.objects.filter(name__startswith='tag_').count()
        
        if count <= 0:
            self.stdout.write("No tags to create")
            return
        
        tags = []
        for i in range(count):
            name = f'tag_{existing_count + i + 1}'
            
            tags.append(Tag(name=name))
        
        if tags:
            Tag.objects.bulk_create(tags)
            self.stdout.write(self.style.SUCCESS(f"Created {len(tags)} tags"))
        else:
            self.stdout.write("No new tags created")
    
    def create_questions(self, count):
        """Создание вопросов"""
        users = list(UserProfile.objects.all())
        tags = list(Tag.objects.all())
        
        if not users:
            self.stdout.write(self.style.WARNING('No users found. Create users first.'))
            return
        
        existing_count = Question.objects.count()
        
        if count <= 0:
            self.stdout.write("No questions to create")
            return
        
        questions = []
        for i in range(count):
            author = random.choice(users)
            
            questions.append(Question(
                title=f'Question #{existing_count + i + 1} about {random.choice(["Django", "Python", "JavaScript", "HTML", "CSS"])}',
                content=FAKE_QUESTION_CONTENT,
                author=author,
                is_active=True
            ))
        
        if questions:
            created_questions = Question.objects.bulk_create(questions)
            self.stdout.write(self.style.SUCCESS(f"Created {len(created_questions)} questions"))
            
            # Добавляем теги к вопросам
            if tags and created_questions:
                self.stdout.write("Adding tags to questions...")
                for question in created_questions:
                    num_tags = random.randint(1, min(5, len(tags)))
                    question_tags = random.sample(tags, num_tags)
                    question.tags.set(question_tags)
            
            self.stdout.write("Questions tagged successfully")
        else:
            self.stdout.write("No questions created")
    
    def create_answers(self, count):
        """Создание ответов"""
        users = list(UserProfile.objects.all())
        questions = list(Question.objects.all())
        
        if not users or not questions:
            self.stdout.write(self.style.WARNING('Need users and questions to create answers.'))
            return
        
        if count <= 0:
            self.stdout.write("No answers to create")
            return
        
        answers = []
        for i in range(count):
            author = random.choice(users)
            question = random.choice(questions)
            
            answers.append(Answer(
                content=f"{FAKE_ANSWER_CONTENT}\n\nThis is answer #{i + 1} to question '{question.title[:50]}...'",
                author=author,
                question=question,
                is_active=True,
                is_correct=random.random() < 0.05  # 5% шанс быть правильным ответом
            ))
        
        if answers:
            Answer.objects.bulk_create(answers)
            self.stdout.write(self.style.SUCCESS(f"Created {len(answers)} answers"))
        else:
            self.stdout.write("No answers created")
    
    def create_votes(self, count):
        """Создание голосов"""
        users = list(UserProfile.objects.all())
        questions = list(Question.objects.all())
        answers = list(Answer.objects.all())
        
        if not users:
            self.stdout.write("No users found for creating votes")
            return
        
        # Голосы за вопросы
        question_votes_created = 0
        if questions:
            for i in range(min(count // 2, len(questions) * 3)):
                user = random.choice(users)
                question = random.choice(questions)
                
                # Создаем голос с проверкой уникальности
                QuestionVote.objects.get_or_create(
                    user=user,
                    question=question,
                    defaults={
                        'is_negative': random.random() < 0.3,
                        'is_active': True
                    }
                )
                question_votes_created += 1
        
        # Голосы за ответы
        answer_votes_created = 0
        if answers:
            for i in range(min(count // 2, len(answers) * 3)):
                user = random.choice(users)
                answer = random.choice(answers)
                
                # Создаем голос с проверкой уникальности
                AnswerVote.objects.get_or_create(
                    user=user,
                    answer=answer,
                    defaults={
                        'is_negative': random.random() < 0.3,
                        'is_active': True
                    }
                )
                answer_votes_created += 1
        
        self.stdout.write(self.style.SUCCESS(
            f"Created {question_votes_created} question votes and {answer_votes_created} answer votes"
        ))
        
    
    