from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from userapp.forms import RegisterForm


class LoginLogoutViewTests(TestCase):
    def setUp(self):
        User = get_user_model()

        self.password = 'senha-teste'
        self.user = User.objects.create_user(username='tester', password=self.password)

    def test_login_page_renders(self):
        url = reverse('userapp:login')

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'userapp/login.html')

    def test_login_with_valid_credentials_redirects(self):
        url = reverse('userapp:login')

        response = self.client.post(url, {'username': self.user.username, 'password': self.password})

        self.assertRedirects(response, reverse('urlapp:my_links'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_login_with_wrong_password_shows_error(self):
        url = reverse('userapp:login')

        response = self.client.post(url, {'username': self.user.username, 'password': 'senhaerradaademais'})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertTrue(response.context['form'].non_field_errors())

    def test_login_respects_next(self):
        next_url = reverse('admin:index')
        url = reverse('userapp:login', query={'next': next_url})

        response = self.client.post(url, {'username': self.user.username, 'password': self.password})

        self.assertRedirects(response, next_url, fetch_redirect_response=False)

    def test_logout_via_post_logs_out(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('userapp:logout'))

        self.assertRedirects(response, reverse('urlapp:index'))
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_logout_via_get_is_not_allowed(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('userapp:logout'))

        self.assertEqual(response.status_code, 405)

        # 405 must not log the user out: a fresh request proves the session survived.
        response = self.client.get(reverse('urlapp:index'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)


class RegisterViewTests(TestCase):
    def setUp(self):
        User = get_user_model()

        self.password = 'senha-teste'
        self.user = User.objects.create_user(username='tester', password=self.password)

    def test_get_renders(self):
        url = reverse('userapp:register')

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'userapp/register.html')

    def test_valid_post_creates_user_with_hashed_password(self):
        url = reverse('userapp:register')
        data = {'username': 'usuario-test2', 'password1': self.password, 'password2': self.password}

        self.client.post(url, data)

        created = get_user_model().objects.get(username=data['username'])
        self.assertNotEqual(created.password, data['password1'])
        self.assertTrue(created.check_password(data['password1']))

    def test_valid_post_redirects_and_logs_in(self):
        url = reverse('userapp:register')
        data = {'username': 'novo_tester', 'password1': self.password, 'password2': self.password}
        response = self.client.post(url, data)

        self.assertRedirects(response, reverse('urlapp:my_links'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_different_passwords_fails(self):
        url = reverse('userapp:register')
        data = {'username': self.user.username + '_novo', 'password1': self.password, 'password2': 'senha-teste-errada'}

        response = self.client.post(url, data)
        form = response.context['form']

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            form,
            'password2',
            RegisterForm.error_messages['password_mismatch']
        )

        existent_user = get_user_model().objects.filter(username=data['username']).exists()
        self.assertFalse(existent_user, f"Erro: O usuário '{data['username']}' foi criado mesmo com erro no formulário!")

    def test_duplicated_user(self):
        url = reverse('userapp:register')
        data = {'username': self.user.username, 'password1': self.password, 'password2': self.password}
        response = self.client.post(url, data)
        form = response.context['form']

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            form,
            'username',
            'Um usuário com este nome de usuário já existe.'
        )
