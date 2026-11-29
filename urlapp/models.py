import secrets
import string

from django.conf import settings
from django.db import IntegrityError, models, transaction

CODE_LENGTH = 7
CODE_ALPHABET = string.ascii_letters + string.digits
MAX_CODE_ATTEMPTS = 10


def gerar_codigo_unico(tamanho=CODE_LENGTH):
    """Sorteia um código com letras e dígitos (62^7 ≈ 3,5 trilhões de combinações)."""
    return ''.join(secrets.choice(CODE_ALPHABET) for _ in range(tamanho))


class Link(models.Model):
    # Sem default: o save() gera o código e trata colisão.
    code = models.CharField(unique=True, max_length=10, blank=True)
    url_destination = models.URLField(max_length=2048)
    url_owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    creation_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tb_link'
        verbose_name = 'Link'
        verbose_name_plural = 'Links'

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        # Código já definido (explícito ou edição): salva normalmente.
        if self.code:
            return super().save(*args, **kwargs)

        for _ in range(MAX_CODE_ATTEMPTS):
            self.code = gerar_codigo_unico()
            try:
                # Savepoint: se o código colidir, desfaz só esta tentativa.
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                continue

        raise RuntimeError('Não foi possível gerar um código único.')
