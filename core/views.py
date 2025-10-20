from django.shortcuts import render

# Create your views here.
def index(request, *args, **kwargs):
    return render(request, 'core/index.html')

def ask(request, *args, **kwargs):
    return render(request, 'core/ask.html')

def question(request, *args, **kwargs):
    return render(request, 'core/question.html')

def login(request, *args, **kwargs):
    return render(request, 'core/login.html')

def signup(request, *args, **kwargs):
    return render(request, 'core/signup.html')
