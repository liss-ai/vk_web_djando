from django.core.management.base import BaseCommand

from core.models import Question, UserProfile, Answer, Tag

import random

FAKE_QUESTION_CONTENT = """
'Lorem ipsum dolor sit amet consectetur adipisicing elit. Ab reiciendis
architecto temporibus exercitationem error dolores nihil cumque unde 
iste eos! Maiores iste voluptatem quia tempore ullam accusantium est,
provident odit?',
"""

FAKE_ANSWER_CONTENT = """
'Lorem ipsum dolor sit amet consectetur adipisicing elit. Ab reiciendis
architecto temporibus exercitationem error dolores nihil cumque unde 
iste eos! Maiores iste voluptatem quia tempore ullam accusantium est,
provident odit?',
"""

class Command(BaseCommand):
    help = 'Fill database with test data'
    
    def add_arguments(self, parser):
        parser.add_argument('ratio', type=int, help='Ratio for generating data', default=10000)
    
    def handle(self, *args, **options):
        ratio = options['ratio']
        
        self.create_users(ratio)
        self.create_tags(ratio)
        self.create_questions(ratio * 10)
        self.create_answers(ratio * 100)
        
        self.stdout.write(self.style.SUCCESS('Database filled successfully!'))
    
    
    def create_users(self, count):
        
        existing_count = UserProfile.objects.all().count()
        users = []
        for i in range(count):
            username = f'user_{existing_count + i + 1}'
            users.append(UserProfile(
                username=username,
                email=f'{username}@example.com',
                password='testpassword123'
            ))
        
        UserProfile.objects.bulk_create(users, batch_size=1000)
    
    def create_tags(self, count):
        
        existing_count = Tag.objects.count()
        tags = []
        for i in range(count):
            name = f'tag_{existing_count + i + 1}'
            tags.append(Tag(name=name))
        
        Tag.objects.bulk_create(tags, batch_size=1000)
    
    def create_questions(self, count):
        
        users = list(UserProfile.objects.all())
        tags = list(Tag.objects.all())
        
        if not users:
            return
        
        existing_count = Question.objects.count()
        
        questions = []
        for i in range(count):
            questions.append(Question(
                title=f'Question #{existing_count + i + 1}',
                content=FAKE_QUESTION_CONTENT,
                author=random.choice(users),
                votes=random.randint(0, 100) 
            ))
        
        created_questions = Question.objects.bulk_create(questions, batch_size=1000)
        
        for question in created_questions:
            question_tags = random.sample(tags, min(random.randint(1, 5), len(tags)))
            question.tags.set(question_tags)
    
    def create_answers(self, count):
        
        users = list(UserProfile.objects.all())
        questions = list(Question.objects.all())
        
        if not users or not questions:
            return
        
        answers = []
        for i in range(count):
            answers.append(Answer(
                content=FAKE_ANSWER_CONTENT,
                author=random.choice(users),
                question=random.choice(questions),
                votes=random.randint(0, 50),
                is_correct=random.random() < 0.1 
            ))
        
        Answer.objects.bulk_create(answers, batch_size=1000)
    
