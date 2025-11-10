import math
from django.shortcuts import render
from django.views.generic import TemplateView

# Create your views here.

class BaseView:
    COUNT_QUESTIONS = 20
    COUNT_ANSWERS = 6
    QUESTIONS_PER_PAGE = 3
    ANSWER_PER_PAGE = 3
    
    def get_popular_tags(self):
        return [
            'python', 'django', 'javascript', 'html', 'css',
            'react', 'c++', 'sql', 'docker', 'git', 'flask',
            'postgresql', 'linux', 'algorithms', 'nginx'
        ]
        
    def get_best_members(self):
        return [
            'Mr. Freeman',
            'Dr. House', 
            'Bender',
            'Queen Victoria',
            'Tony Stark',
            'Sherlock Holmes'
        ]
    
    def get_questions(self):
        tags = self.get_popular_tags()
        questions = [{
            'id': i + 1,  
            'question_header': f'Question #{i + 1}',
            'question_description': 'Lorem ipsum dolor sit amet consectetur adipisicing elit. Ab reiciendis architecto temporibus exercitationem error dolores nihil cumque unde iste eos! Maiores iste voluptatem quia tempore ullam accusantium est, provident odit?',
            'question_count_ans': self.COUNT_ANSWERS,
            'question_tags': tags[i % 4:i % 4 + 3],
            'question_votes': i // 7 + i % 4,
        } for i in range(self.COUNT_QUESTIONS)]
        return questions
    
    def get_answers_for_question(self, question_id):
        return [{
                'id': i + 1,
                'answer_content': f'This is answer #{i + 1} for question {question_id}. Lorem ipsum dolor sit amet consectetur adipisicing elit.',
                'answer_votes': (i + 1) * 2,
                'answer_author': f'Expert{i + 1}',
                } for i in range(self.COUNT_ANSWERS)]
    
    def get_base_context(self, context):
        context['popular_tags'] = self.get_popular_tags()
        context['best_members'] = self.get_best_members()
        return context
    
    
class IndexView(BaseView, TemplateView):
    http_method_names = ['get',]
    template_name = 'core/index.html'
    
    def get_context_data(self, **kwargs):
        context = super(IndexView, self).get_context_data(**kwargs)
        page = int(self.request.GET.get('page', 1))
        max_page = math.ceil(self.COUNT_QUESTIONS / self.QUESTIONS_PER_PAGE)
        
        context['page'] = page
        context['questions'] = self.get_questions()[(page - 1) * self.QUESTIONS_PER_PAGE:page * self.QUESTIONS_PER_PAGE]
        context['pages'] = [i for i in range(1, max_page + 1)]
        return self.get_base_context(context)


class QuestionView(BaseView, TemplateView):
    http_method_names = ['get',]
    template_name = 'core/question.html' 
    
    def get_question_id(self):
        return self.kwargs.get('question_id', None)
    
    def get_question_by_id(self, question_id):
        questions = self.get_questions()
        for q in questions:
            if q['id'] == question_id:  
                return q
        return None
    
    def get_context_data(self, **kwargs):
        context = super(QuestionView, self).get_context_data(**kwargs)
        
        question_id = self.get_question_id()
        if not question_id:
            return self.get_base_context(context)
            
        question = self.get_question_by_id(question_id)
        if not question:
            return self.get_base_context(context)
            
        answers = self.get_answers_for_question(question_id)
        page = int(self.request.GET.get('page', 1))
        max_page = math.ceil(len(answers) / self.ANSWER_PER_PAGE)  
        
        context['page'] = page
        context['question'] = question
        context['answers'] = answers[(page - 1) * self.ANSWER_PER_PAGE:page * self.ANSWER_PER_PAGE]
        context['answers_count'] = len(answers)  
        context['pages'] = [i for i in range(1, max_page + 1)]
        return self.get_base_context(context)

    
class TagView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/index.html' 
    
    def get_tag_name(self):
        return self.kwargs.get('tag_name', None)
    
    def get_questions_for_tag(self, tag_name):
        questions = self.get_questions()  
        questions_for_tags = []
        for q in questions:
            if tag_name in q['question_tags']:
                questions_for_tags.append(q)
        return questions_for_tags
    
    def get_context_data(self, **kwargs):
        context = super(TagView, self).get_context_data(**kwargs)
        tag_name = self.get_tag_name()
        page = int(self.request.GET.get('page', 1))
        
        all_questions = self.get_questions_for_tag(tag_name)
        total_questions = len(all_questions)
        max_page = math.ceil(total_questions / self.QUESTIONS_PER_PAGE) if total_questions > 0 else 1
        
        context['is_tag_page'] = True
        context['current_tag'] = tag_name
        context['questions'] = all_questions[(page - 1) * self.QUESTIONS_PER_PAGE:page * self.QUESTIONS_PER_PAGE]
        context['pages'] = [i for i in range(1, max_page + 1)]
        
        return self.get_base_context(context)


class HotView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/index.html' 
    
    def get_hot_questions(self):
        questions = self.get_questions()
        
        sorted_questions = sorted(questions, key=lambda x: x['question_votes'], reverse=True)
        top_questions = sorted_questions[:3]
        
        return top_questions
    
    def get_context_data(self, **kwargs):
        context = super(HotView, self).get_context_data(**kwargs)  
        page = int(self.request.GET.get('page', 1))
        
        all_questions = self.get_hot_questions()
        total_questions = len(all_questions)
        max_page = math.ceil(total_questions / self.QUESTIONS_PER_PAGE) if total_questions > 0 else 1
        
        context['is_hot_page'] = True 
        context['questions'] = all_questions[(page - 1) * self.QUESTIONS_PER_PAGE:page * self.QUESTIONS_PER_PAGE]
        context['pages'] = [i for i in range(1, max_page + 1)]
        
        return self.get_base_context(context)
    


class LoginView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/login.html' 
    
    def get_context_data(self, **kwargs):
        context = super(LoginView, self).get_context_data(**kwargs)  
        
        return self.get_base_context(context)


class SignupView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/signup.html' 
    
    def get_context_data(self, **kwargs):
        context = super(SignupView, self).get_context_data(**kwargs)  
        
        return self.get_base_context(context)
    
class AskView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/ask.html' 
    
    def get_context_data(self, **kwargs):
        context = super(AskView, self).get_context_data(**kwargs)  
        
        return self.get_base_context(context)