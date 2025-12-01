import math
from django.shortcuts import render, get_object_or_404
from django.views.generic import TemplateView

from core.models import Question, Answer, Tag, UserProfile

def paginate(objects_list, request, per_page=10):
    try:
        page = int(request.GET.get('page', 1))
    except (TypeError, ValueError):
        page = 1
    
    if page < 1:
        page = 1
    
    total_objects = len(objects_list)
    
    if total_objects == 0 or total_objects <= per_page:
        return {
            'objects': objects_list,
            'current_page': 1,
            'total_pages': 1,
            'pages': [],
            'has_previous': False,
            'has_next': False,
            'previous_page': None,
            'next_page': None,
            'show_pagination': False, 
        }
    
    total_pages = math.ceil(total_objects / per_page)
    
    if page > total_pages:
        page = total_pages
    
    start_index = (page - 1) * per_page
    end_index = start_index + per_page
    
    page_objects = objects_list[start_index:end_index]
    
    paginator_range = 2
    start_page = max(1, page - paginator_range)
    end_page = min(total_pages, page + paginator_range)
    
    pages = list(range(start_page, end_page + 1))
    
    return {
        'objects': page_objects,
        'current_page': page,
        'total_pages': total_pages,
        'pages': pages,
        'has_previous': page > 1,
        'has_next': page < total_pages,
        'previous_page': page - 1 if page > 1 else None,
        'next_page': page + 1 if page < total_pages else None,
        'show_pagination': total_pages > 1,  
        }


class BaseView:
    
    QUESTIONS_PER_PAGE = 3
    ANSWERS_PER_PAGE = 3
    
    def get_popular_tags(self):
        return Tag.get_popular_tags()
        
    def get_best_members(self):
        return UserProfile.get_best_members()
    
    def get_base_context(self, context):
        context['popular_tags'] = self.get_popular_tags()
        context['best_members'] = self.get_best_members()
        return context
    
    
class IndexView(BaseView, TemplateView):
    http_method_names = ['get',]
    template_name = 'core/index.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        questions = Question.get_new_questions()
        pagination_data = paginate(questions, self.request, self.QUESTIONS_PER_PAGE)
        
        context.update(pagination_data)
        return self.get_base_context(context)


class QuestionView(BaseView, TemplateView):
    http_method_names = ['get',]
    template_name = 'core/question.html' 
    
    def get_question_id(self):
        return self.kwargs.get('question_id', None)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        question_id = self.get_question_id()
        if not question_id:
            return self.get_base_context(context)
        
        question = Question.get_question_by_id(question_id)
        if not question:
            return self.get_base_context(context)
            
        answers = Answer.get_answers_for_question(question_id)
        pagination_data = paginate(answers, self.request, self.ANSWERS_PER_PAGE)
        
        context.update(pagination_data)
        context['question'] = question
        context['answers_count'] = answers.count()
        return self.get_base_context(context)

    
class TagView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/index.html' 
    
    def get_tag_name(self):
        return self.kwargs.get('tag_name', None)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tag_name = self.get_tag_name()
        
        if not tag_name:
            return self.get_base_context(context)
        
        questions = Question.get_questions_for_tag(tag_name)
        pagination_data = paginate(questions, self.request, self.QUESTIONS_PER_PAGE)
        
        context.update(pagination_data)
        context['is_tag_page'] = True
        context['current_tag'] = tag_name
        
        return self.get_base_context(context)


class HotView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/index.html' 
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        questions = Question.get_hot_questions()
        pagination_data = paginate(questions, self.request, self.QUESTIONS_PER_PAGE)
        
        context.update(pagination_data)
        context['is_hot_page'] = True 
        
        return self.get_base_context(context)
    

class LoginView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/login.html' 
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)  
        return self.get_base_context(context)


class SignupView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/signup.html' 
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)  
        return self.get_base_context(context)
    

class AskView(BaseView, TemplateView):  
    http_method_names = ['get',]
    template_name = 'core/ask.html' 
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)  
        return self.get_base_context(context)