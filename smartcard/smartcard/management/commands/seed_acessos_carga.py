from datetime import datetime, timedelta, timezone
import random

from django.core.management.base import BaseCommand, CommandError

from smartcard.models import Acesso, Usuario


MAX_ACESSOS_POR_USUARIO = 150_000
TAMANHO_LOTE = 1_000
INICIO_ACESSOS = datetime(2020, 1, 1, tzinfo=timezone.utc)


class Command(BaseCommand):
    help = "Gera acessos sintéticos para testar volume de dados em desenvolvimento."

    def add_arguments(self, parser):
        parser.add_argument(
            "--acessos-por-usuario",
            type=int,
            default=MAX_ACESSOS_POR_USUARIO,
            help=f"Quantidade a gerar para cada usuário (máximo: {MAX_ACESSOS_POR_USUARIO}).",
        )
        parser.add_argument(
            "--confirmar",
            action="store_true",
            help="Grava os usuários e acessos. Sem esta opção, apenas mostra a prévia.",
        )

    def handle(self, *args, **options):
        quantidade = options["acessos_por_usuario"]
        if quantidade < 1 or quantidade > MAX_ACESSOS_POR_USUARIO:
            raise CommandError(
                f"--acessos-por-usuario deve estar entre 1 e {MAX_ACESSOS_POR_USUARIO}."
            )

        usuarios_teste = [
            {
                "matricula": "CARGA-TESTE-001",
                "nome_usuario": "Usuário teste de carga 1",
            },
            {
                "matricula": "CARGA-TESTE-002",
                "nome_usuario": "Usuário teste de carga 2",
            },
        ]
        total = quantidade * len(usuarios_teste)

        if not options["confirmar"]:
            self.stdout.write(
                self.style.WARNING(
                    f"Prévia: seriam criados até {total:,} acessos "
                    f"({quantidade:,} para cada usuário). "
                    "Use --confirmar para gravar."
                )
            )
            return

        for dados_usuario in usuarios_teste:
            usuario, criado = Usuario.objects.get_or_create(
                matricula=dados_usuario["matricula"],
                defaults={
                    "nome_usuario": dados_usuario["nome_usuario"],
                    "categoriaUsuario": "TESTE",
                    "esta_ativo": True,
                },
            )
            if criado:
                self.stdout.write(f"Criado usuário de teste {usuario.matricula}.")
            else:
                self.stdout.write(f"Usando usuário existente {usuario.matricula}.")

            self._criar_acessos(usuario, quantidade)

        self.stdout.write(self.style.SUCCESS("Geração de acessos de teste concluída."))

    def _criar_acessos(self, usuario, quantidade):
        acessos_teste = Acesso.objects.filter(
            usuario=usuario,
            desc_area="LAB_TESTE",
            desc_leitor="LEITOR_CARGA",
            desc_evento__startswith="CARGA_TESTE_",
        )
        existentes = acessos_teste.count()

        for inicio_lote in range(0, quantidade, TAMANHO_LOTE):
            fim_lote = min(inicio_lote + TAMANHO_LOTE, quantidade)
            lote = [
                Acesso(
                    usuario=usuario,
                    data_acesso=INICIO_ACESSOS + timedelta(minutes=indice),
                    desc_evento=f"CARGA_TESTE_{indice + 1:06d}",
                    desc_area="LAB_TESTE",
                    desc_leitor="LEITOR_CARGA",
                    ent_sai="1" if indice % 2 == 0 else "0",
                    apontamento=random.randint(1, 2) if (indice + 1) % 500 == 0 else 0,
                    eh_agendado=random.choice([True, False])
                )
                for indice in range(inicio_lote, fim_lote)
            ]
            Acesso.objects.bulk_create(
                lote,
                batch_size=TAMANHO_LOTE,
                ignore_conflicts=True,
            )

        atuais = acessos_teste.count()
        self.stdout.write(
            f"{usuario.matricula}: {atuais:,} acesso(s) de teste no total "
            f"({atuais - existentes:,} novo(s) nesta execução)."
        )
