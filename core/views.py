import math

from django.shortcuts import render
from django.views.generic import TemplateView

# Create your views here.
def ask(request, *args, **kwargs):
    return render(request, 'core/ask.html')

def question(request, *args, **kwargs):
    return render(request, 'core/question.html')

def login(request, *args, **kwargs):
    return render(request, 'core/login.html')

def signup(request, *args, **kwargs):
    return render(request, 'core/signup.html')

class IndexView(TemplateView):
    http_method_names = ['get',]
    template_name = 'core/index.html'
    COUNT_QUESTIONS = 20
    QUESTIONS_PER_PAGE = 3
    MAX_PAGE = math.ceil(COUNT_QUESTIONS / QUESTIONS_PER_PAGE)
    
    def get_questions(self):
        return [{
            'id': i + 1,
            'question_header': f'Question #{i + 1}',
            'question_description': 'Lorem ipsum dolor sit amet consectetur adipisicing elit. Ab reiciendis architecto temporibus exercitationem error dolores nihil cumque unde iste eos! Maiores iste voluptatem quia tempore ullam accusantium est, provident odit?',
            'question_answers': '...',
            'question_tags': '...'
        } for i in range(self.COUNT_QUESTIONS)]
    
    def get_context_data(self, **kwargs):
        context = super(IndexView, self).get_context_data(**kwargs)
        page = int(self.request.GET.get('page', 1))
        
        context['page'] = page
        context['questions'] = self.get_questions()[(page - 1) * self.QUESTIONS_PER_PAGE:page * self.QUESTIONS_PER_PAGE]
        context['pages'] = [i for i in range(1, self.MAX_PAGE + 1)]
        return context

    def dispatch(self, request, *args, **kwargs):
        return super(IndexView, self).dispatch(request, *args, **kwargs)
