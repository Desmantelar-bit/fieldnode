from django.core.management.base import BaseCommand, CommandError

from api_tcc.services.chain import verify_chain


class Command(BaseCommand):
    help = "Verifica a integridade criptografica da cadeia de auditoria."

    def handle(self, *args, **options):
        result = verify_chain()
        if not result["valid"]:
            self.stdout.write(self.style.ERROR(f"CADEIA INVALIDA: primeiro elo quebrado seq={result['first_broken_seq']}"))
            raise CommandError("cadeia de auditoria adulterada")
        self.stdout.write(self.style.SUCCESS(f"CADEIA VALIDA: {result['entries']} elo(s); ultimo hash={result['last_hash']}"))
