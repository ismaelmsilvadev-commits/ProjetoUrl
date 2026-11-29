from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Link, gerar_codigo_unico

PASSWORD = 'Senha-Forte-123'


class GerarCodigoUnicoTests(TestCase):
    def test_default_code_has_seven_letters_or_digits(self):
        self.assertRegex(gerar_codigo_unico(), r'^[a-zA-Z0-9]{7}$')


class LinkModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='tester', password=PASSWORD)

    @mock.patch('urlapp.models.gerar_codigo_unico')
    def test_save_retries_when_code_collides(self, mock_gerar):
        Link.objects.create(code='ABC1234', url_destination='https://a.example.com/', url_owner=self.user)
        # As duas primeiras tentativas colidem; a terceira é livre.
        mock_gerar.side_effect = ['ABC1234', 'ABC1234', 'XYZ9876']

        link = Link.objects.create(url_destination='https://b.example.com/', url_owner=self.user)

        self.assertEqual(link.code, 'XYZ9876')
        self.assertEqual(mock_gerar.call_count, 3)

    @mock.patch('urlapp.models.gerar_codigo_unico', return_value='DUPLICA')
    def test_save_gives_up_after_max_attempts(self, mock_gerar):
        Link.objects.create(code='DUPLICA', url_destination='https://a.example.com/', url_owner=self.user)

        with self.assertRaises(RuntimeError):
            Link.objects.create(url_destination='https://b.example.com/', url_owner=self.user)


class RedirectUrlViewTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username='tester', password=PASSWORD)
        self.link = Link.objects.create(url_destination='https://google.com/', url_owner=user)

    def test_unknown_code_returns_404(self):
        response = self.client.get(reverse('urlapp:redirect', kwargs={'code': 'nao-existe'}))

        self.assertEqual(response.status_code, 404)

    def test_valid_code_redirects_to_destination(self):
        response = self.client.get(reverse('urlapp:redirect', kwargs={'code': self.link.code}))

        # 302, não 301
        self.assertRedirects(response, self.link.url_destination, status_code=302, fetch_redirect_response=False)

    def test_admin_not_captured_by_code_route(self):
        url = reverse('admin:index')

        response = self.client.get(url)

        self.assertRedirects(response, reverse('admin:login', query={'next': url}))


class MyLinksViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='ana', password=PASSWORD)
        self.other = User.objects.create_user(username='bia', password=PASSWORD)
        self.url = reverse('urlapp:my_links')

    def test_guest_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response, reverse('userapp:login', query={'next': self.url}), fetch_redirect_response=False
        )

    def test_user_sees_only_own_links(self):
        Link.objects.create(code='anaLink', url_destination='https://ana.example.com/', url_owner=self.user)
        Link.objects.create(code='biaLink', url_destination='https://bia.example.com/', url_owner=self.other)
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertContains(response, 'https://ana.example.com/')
        self.assertNotContains(response, 'https://bia.example.com/')

    def test_valid_post_creates_link_owned_by_user(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, {'url_destination': 'https://example.com/'})

        self.assertRedirects(response, self.url)
        link = Link.objects.get(url_destination='https://example.com/')
        self.assertEqual(link.url_owner, self.user)

    def test_owner_cannot_be_forged(self):
        self.client.force_login(self.user)
        data = {'url_destination': 'https://example.com/', 'url_owner': self.other.pk}

        self.client.post(self.url, data)

        link = Link.objects.get(url_destination='https://example.com/')
        self.assertEqual(link.url_owner, self.user)

    def test_invalid_url_is_rejected(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, {'url_destination': 'javascript:alert(1)'})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors['url_destination'])
        self.assertFalse(Link.objects.exists())


class LinkDeleteViewTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='ana', password=PASSWORD)
        self.other = User.objects.create_user(username='bia', password=PASSWORD)
        self.link = Link.objects.create(url_destination='https://ana.example.com/', url_owner=self.user)
        self.url = reverse('urlapp:delete', kwargs={'code': self.link.code})

    def test_owner_can_delete(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url)

        self.assertRedirects(response, reverse('urlapp:my_links'))
        self.assertFalse(Link.objects.filter(pk=self.link.pk).exists())

    def test_other_user_gets_404_and_link_survives(self):
        self.client.force_login(self.other)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 404)
        self.assertTrue(Link.objects.filter(pk=self.link.pk).exists())

    def test_get_is_not_allowed(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 405)
        self.assertTrue(Link.objects.filter(pk=self.link.pk).exists())
