import { useEffect, useState } from "react";
import {
  prepararUsuariosAtivos,
  type UsuarioComNome,
} from "../components/relatorios/StatusUsuario";
import {
  carregarAcessosAtivosComCertificado,
  carregarUsuariosComCertificado,
} from "../services/usuariosAtivosCertificado";
import "./css/UsuariosAtivosLaboratorio.css";

const INTERVALO_ATUALIZACAO = 30_000;

function formatarHora(data: Date) {
  return data.toLocaleTimeString("pt-BR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

function obterIniciais(nome: string) {
  return nome.trim().split(/\s+/).slice(0, 2).map((parte) => parte[0]).join("").toLocaleUpperCase("pt-BR");
}

export default function UsuariosAtivosLaboratorio() {
  const [usuarios, setUsuarios] = useState<UsuarioComNome[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [atualizadoEm, setAtualizadoEm] = useState<Date | null>(null);

  useEffect(() => {
    let desmontado = false;
    let requisicaoEmAndamento = false;

    async function atualizarUsuarios() {
      if (requisicaoEmAndamento) return;
      requisicaoEmAndamento = true;

      try {
        const [listaUsuarios, acessos] = await Promise.all([
          carregarUsuariosComCertificado(),
          carregarAcessosAtivosComCertificado(),
        ]);
        const { usuariosLab } = prepararUsuariosAtivos(
          listaUsuarios,
          acessos,
        );

        if (!desmontado) {
          setUsuarios(usuariosLab);
          setAtualizadoEm(new Date());
          setErro(null);
        }
      } catch (error) {
        if (!desmontado) {
          setErro(error instanceof Error ? error.message : "Não foi possível carregar as presenças.");
        }
      } finally {
        requisicaoEmAndamento = false;
        if (!desmontado) setCarregando(false);
      }
    }

    void atualizarUsuarios();
    const intervalo = window.setInterval(() => {
      void atualizarUsuarios();
    }, INTERVALO_ATUALIZACAO);

    return () => {
      desmontado = true;
      window.clearInterval(intervalo);
    };
  }, []);

  const total = usuarios.length;
  const substantivo = total === 1 ? "pessoa" : "pessoas";

  return (
    <main className="lab-screen">
      <header className="lab-screen-header">
        <div className="lab-screen-brand">
          <div className="lab-screen-logo" aria-hidden="true">LAB</div>
          <div>
            <p className="lab-screen-eyebrow">CONTROLE DE ACESSO</p>
            <h1>Quem está no laboratório?</h1>
          </div>
        </div>
        <div className={`lab-screen-connection${erro ? " lab-screen-connection-error" : ""}`}>
          <span className="lab-screen-connection-dot" aria-hidden="true" />
          <div>
            <strong>{erro ? "Falha na atualização" : "Monitoramento ativo"}</strong>
            <span>
              {atualizadoEm ? `Atualizado às ${formatarHora(atualizadoEm)}` : erro ? "Verifique a conexão" : "Conectando ao sistema"}
            </span>
          </div>
        </div>
      </header>

      <div className="lab-screen-content">
        <section className="lab-screen-count" aria-label="Quantidade de pessoas no laboratório">
          <p className="lab-screen-count-label">PRESENTES AGORA</p>
          <div className="lab-screen-count-value" aria-live="polite">
            {carregando ? "—" : total}
          </div>
          <h2>{substantivo} no laboratório</h2>
          <p className="lab-screen-count-note">Atualização automática a cada 30 segundos.</p>
        </section>

        <section className="lab-screen-people" aria-labelledby="lab-screen-people-title">
          <div className="lab-screen-people-header">
            <div>
              <p className="lab-screen-eyebrow">STATUS DO ESPAÇO</p>
              <h2 id="lab-screen-people-title">Pessoas no laboratório</h2>
            </div>
            <span className="lab-screen-people-total">
              {carregando ? "…" : `${total} ${substantivo}`}
            </span>
          </div>

          {erro && (
            <div className="lab-screen-error" role="status">
              {atualizadoEm ? `${erro} Exibindo os últimos dados recebidos.` : erro}
            </div>
          )}

          {carregando ? (
            <div className="lab-screen-message" role="status">
              <span className="lab-screen-spinner" aria-hidden="true" />
              Carregando presenças...
            </div>
          ) : usuarios.length === 0 ? (
            <div className="lab-screen-message lab-screen-empty">
              <strong>{erro ? "Presenças indisponíveis" : "Laboratório vazio"}</strong>
              <span>
                {erro
                  ? "Aguardando conexão para consultar a lista."
                  : "Nenhuma pessoa está registrada no laboratório agora."}
              </span>
            </div>
          ) : (
            <ul className="lab-screen-list">
              {usuarios.map((usuario) => (
                <li className="lab-screen-person" key={usuario.usuario_id}>
                  <span className="lab-screen-avatar" aria-hidden="true">
                    {obterIniciais(usuario.nome_usuario)}
                  </span>
                  <span className="lab-screen-person-name">{usuario.nome_usuario}</span>
                  <span className="lab-screen-person-entry">
                    <span>ENTRADA</span>
                    <strong>{formatarHora(new Date(usuario.data_acesso))}</strong>
                  </span>
                  <span className="lab-screen-present">
                    <span aria-hidden="true" />
                    PRESENTE
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <footer className="lab-screen-footer">
        <span>LABACESS <span aria-hidden="true">/</span> PRESENÇA EM TEMPO REAL</span>
        <span>Atualização automática a cada 30 segundos</span>
      </footer>
    </main>
  );
}
