from django.shortcuts import render
from .models import Articles
from django.views.generic import DeleteView


def news_home(request):
    news = Articles.objects.order_by('-date')
    return render(request, 'news/news_home.html', {'news': news})

class NewsDetailView(DeleteView):
    model = Articles
    template_name = 'news/details_view.html'
    context_object_name = 'article'
    