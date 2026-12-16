from django.db import models

class Usuario(models.Model):
    matricula = models.CharField(max_length=20, unique=True)
    nome_usuario = models.CharField(max_length=100)
    categoriaUsuario = models.CharField(max_length=50, blank=True, null=True)
    user_auth = models.BigIntegerField(null=True, blank=True)
    username_mrbs = models.CharField(max_length=100, blank=True, null=True)
    esta_ativo = models.BooleanField(default=True)
    esta_treinado = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.nome_usuario} ({self.matricula})"

class Acesso(models.Model):
    usuario = models.ForeignKey(Usuario, to_field = 'matricula', related_name ='acessos', on_delete=models.CASCADE) 
    data_acesso = models.DateTimeField(null=True, blank=True)
    desc_evento = models.CharField(max_length=100) 
    desc_area = models.CharField(max_length=100) 
    desc_leitor = models.CharField(max_length=100) 
    ent_sai = models.CharField(max_length=10) 
    eh_agendado = models.BooleanField(default=True) 
    apontamento = models.IntegerField(default=0) 
    # 0 = acesso sem erro
    # 1 = acesso indevido
    # 2 = acesso inconsistente 
    # 3 = acesso com erro mas já visto
    
    class Meta: 
        unique_together = ('usuario', 'data_acesso', 'desc_evento', 'desc_area', 'ent_sai') 

    def __str__(self): 
        return f"Acesso de {self.usuario.nome_usuario} em {self.data_acesso}" 

class Processamento(models.Model):
    STATUS_CHOICES = [("PENDING", "Pendente"), ("PROCESSANDO", "Processando"), ("SUCCESS", "Sucesso"), ("ERRO", "Erro"),]

    task_id = models.CharField(max_length=255, unique=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    user = models.CharField(max_length=100,  null=True, unique=False)
    task_id_parent = models.CharField(max_length=255, null=True, unique=False)
    task_name = models.CharField(max_length=255, null=True, unique=False)

    class Meta:
        unique_together = ('id', 'task_id', 'status')

    def __str__(self):
        return f"{self.task_id} - {self.status}"

class LoggerErro(models.Model):
    mensagem = models.TextField()
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "logger_erro"
        ordering = ["-data", "-id"]

    def __str__(self):
        return f"Erro RPA {self.id} em {self.data}"

class Emails(models.Model):
    email = models.EmailField(unique=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    criado_por = models.CharField(max_length=100, null=True, unique=False)
    modificado_em = models.DateTimeField(auto_now=True)
    modificado_por = models.CharField(max_length=100, null=True, unique=False)
    esta_ativo = models.BooleanField(default=True)
    ativado = models.BooleanField(default=True)
    
class MrbsEntry(models.Model):
    id = models.IntegerField(primary_key=True)
    start_time = models.IntegerField()
    end_time = models.IntegerField()
    repeat_id = models.IntegerField(null=True, blank=True)
    timestamp = models.IntegerField()
    created_by = models.CharField(max_length=80, db_column="create_by")
    modified_by = models.CharField(max_length=80)
    name = models.CharField(max_length=80)
    type = models.IntegerField()
    description = models.TextField()
    status = models.IntegerField()
    reminded = models.IntegerField()
    info_time = models.IntegerField()
    info_user = models.CharField(max_length=80)
    info_text = models.TextField()

    class Meta:
        managed = False
        db_table = "mrbs_entry"

class NotificacaoUsuario(models.Model):
    usuario_id = models.CharField(max_length=20)
    acesso = models.ForeignKey(Acesso, null=True, blank=True, on_delete=models.CASCADE, related_name="notificacoes")
    
class PermissoesSistema(models.Model):
    id_usuario = models.CharField(max_length=20, unique=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    grupos = models.JSONField(default=list, blank=True)
    nome = models.CharField(max_length=100, null=True, blank=True)
    sobrenome = models.CharField(max_length=100, null=True, blank=True)
    username = models.CharField(max_length=150, null=True, blank=True)
    academic_id = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    treinado = models.BooleanField(default=False)
    expiracao_treinamento = models.DateTimeField(null=True, blank=True)
    
    @property
    def is_authorized(self):
        """
        Verifica se o usuário possui autorização com base em suas permissões.
        Retorna True se o usuário for staff, superusuário ou gerente, caso contrário, retorna False.
        """
        return self.is_superuser or self.is_staff or any(
            grupo in ("manager", "staff") for grupo in self.grupos
        )

    @property
    def is_manager(self):
        return "manager" in self.grupos
    
class LogSistema(models.Model):
    usuario_id = models.ForeignKey(PermissoesSistema, to_field="id_usuario", on_delete=models.CASCADE, related_name="logs")
    acao = models.CharField(max_length=255)
    pagina = models.CharField(max_length=255)
    data_hora = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data_hora"]
        
class ConfigPorta(models.Model):
    porta = models.CharField(max_length=20, unique=True)
    apontamento = models.CharField(max_length=100, default="0")

    def __str__(self):
        return f"Porta {self.porta} - Apontamento {self.apontamento}"