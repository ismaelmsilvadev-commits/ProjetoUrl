from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Link


class RedirectUrlViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='tester', password='senha-de-teste')

        self.link = Link.objects.create(url_destination='https://google.com/', url_owner=self.user)

    def test_unknown_code_returns_404(self):
        url = reverse('urlapp:redirect', kwargs={'code': 'nao-existe'})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_valid_code_redirects_to_destination(self):
        url = reverse('urlapp:redirect', kwargs={'code': self.link.code})
        response = self.client.get(url)

        # 302, não 301
        self.assertRedirects(response, self.link.url_destination, status_code=302, fetch_redirect_response=False)

    def test_admin_not_captured_by_code_route(self):
        url = reverse('admin:index')
        response = self.client.get(url)
        expected_url = f"{reverse('admin:login')}?next={url}"
        self.assertRedirects(response, expected_url)


class MyLinksViewTests(TestCase):

    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='tester', password='senha-de-teste')

        self.link = Link.objects.create(url_destination='https://google.com/', url_owner=self.user)

    def test_guest_is_redirected_to_login(self):
        url = reverse('urlapp:my_links')
        response = self.client.get(url)
        expected_url = reverse('userapp:login', query={'next': url})

        self.assertRedirects(response, expected_url, fetch_redirect_response=False)

    def test_userA_dont_see_userBs_list(self):
        self.client.force_login(self.user)
        url = reverse('urlapp:my_links')
        UserB = get_user_model().objects.create_user(
            username='userB',
            password='senha-de-teste-usuarioB'
        )
        link_userA = Link.objects.create(
            code= 'abwqlp',
            url_destination= 'https://getbootstrap.com/',
            url_owner=self.user
        )
        link_userB = Link.objects.create(
            code='dcxzpb',
            url_destination='https://youtube.com/',
            url_owner=UserB
        )
        response = self.client.get(url)
        list_of_links = response.context['links']
        list_of_links_userB = link_userB

        self.assertNotIn(list_of_links_userB,  list_of_links)
        self.assertNotContains(response, 'https://youtube.com/')
        self.assertContains(response, 'https://getbootstrap.com/')

        self.client.force_login(UserB)
        response = self.client.get(url)
        list_of_links = response.context['links']

        self.assertNotIn(link_userA, list_of_links)
        self.assertNotContains(response, 'https://getbootstrap.com/')
        self.assertContains(response, 'https://youtube.com/')


