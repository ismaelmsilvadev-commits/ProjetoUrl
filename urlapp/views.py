from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, RedirectView, TemplateView

from .forms import LinkForm
from .models import Link


class IndexView(TemplateView):
    template_name = 'urlapp/index.html'


class RedirectUrlView(RedirectView):
    permanent = False  # 302: o navegador não guarda em cache

    def get_redirect_url(self, *args, **kwargs):
        link = get_object_or_404(Link, code=self.kwargs['code'])
        return link.url_destination


class LinksView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    form_class = LinkForm
    template_name = 'urlapp/my_links.html'
    success_url = reverse_lazy('urlapp:my_links')
    success_message = 'Link criado!'

    def form_valid(self, form):
        # O dono vem da sessão, nunca do formulário.
        form.instance.url_owner = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['links'] = Link.objects.filter(url_owner=self.request.user).order_by('-creation_date')
        return context


class LinkDeleteView(LoginRequiredMixin, SuccessMessageMixin, DeleteView):
    http_method_names = ['post']
    slug_field = 'code'
    slug_url_kwarg = 'code'
    success_url = reverse_lazy('urlapp:my_links')
    success_message = 'Link excluído.'

    def get_queryset(self):
        # Link de outro usuário não é encontrado: 404.
        return Link.objects.filter(url_owner=self.request.user)
