import { useState } from "react";
import Menu from "../components/style/Menu";
import EmailsAdmin from "../components/adm/EmailsAdmin";
import UsuariosAdmin from "../components/adm/UsuariosAdmin";
import UsuariosUsersServiceAdmin from "../components/adm/UsuariosUsersServiceAdmin";
import ConfiguracoesAdmin from "../components/adm/ConfiguracoesAdmin";
import ErrosRpaAdmin from "../components/adm/ErrosRpaAdmin";
import ErrosProcessamentoAdmin from "../components/adm/ErrosProcessamentoAdmin";
import LogsSistemaAdmin from "../components/adm/LogsSistemaAdmin";
import { usePermissoes } from "../hooks/usePermissoes";

type SecaoAdmin = "usuarios" | "users_service" | "emails" | "configuracoes" | "logs";

const CARTOES_ADMIN: {
  secao: SecaoAdmin;
  titulo: string;
  descricao: string;
  icone: string;
  cor: string;
  fundo: string;
  corTextoBotao: string;
}[] = [
  {
    secao: "usuarios",
    titulo: "Usuários SmartCard",
    descricao: "Consulte e gerencie os usuários cadastrados no sistema.",
    icone: "fa-users",
    cor: "#17a2b8",
    fundo: "rgba(23, 162, 184, 0.12)",
    corTextoBotao: "#fff",
  },
  {
    secao: "users_service",
    titulo: "Usuários Users_Service",
    descricao: "Consulte os usuários cadastrados no Users_Service.",
    icone: "fa-user-friends",
    cor: "#007bff",
    fundo: "rgba(0, 123, 255, 0.12)",
    corTextoBotao: "#fff",
  },
  {
    secao: "emails",
    titulo: "E-mails",
    descricao: "Gerencie os e-mails que recebem notificações do sistema.",
    icone: "fa-envelope",
    cor: "#d39e00",
    fundo: "rgba(255, 193, 7, 0.16)",
    corTextoBotao: "#fff",
  },
  {
    secao: "configuracoes",
    titulo: "Configurações",
    descricao: "Consulte as opções de configuração e administração.",
    icone: "fa-cogs",
    cor: "#28a745",
    fundo: "rgba(40, 167, 69, 0.12)",
    corTextoBotao: "#fff",
  },
  {
    secao: "logs",
    titulo: "Logs do sistema",
    descricao: "Consulte atividades e erros recentes do sistema.",
    icone: "fa-clipboard-list",
    cor: "#dc3545",
    fundo: "rgba(220, 53, 69, 0.12)",
    corTextoBotao: "#fff",
  },
];

export default function Adm() {
  const [secaoAtiva, setSecaoAtiva] = useState<SecaoAdmin | null>(null);
  const { isSuperuser, loading } = usePermissoes();

  if (loading || !isSuperuser) {
    return (
      <div className="wrapper">
        <Menu />
        <div className="content-wrapper">
          <section className="content p-3 p-md-4">
            {loading ? (
              <div className="text-muted" role="status">Verificando permissões...</div>
            ) : (
              <div className="alert alert-danger" role="alert">
                Esta conta não tem permissão para acessar a área administrativa.
              </div>
            )}
          </section>
        </div>
      </div>
    );
  }

  return (
    <div className="wrapper">
      <Menu/>
      <div className="content-wrapper">
        <section className="content-header px-3 px-md-4 pt-4 pb-2">
          <div className="d-flex flex-column flex-md-row justify-content-between align-items-md-center">
          <div>
            <h1 className="font-weight-bold text-dark mb-1" style={{ fontSize: "26px" }}>
              <i className="fas fa-user-cog mr-2 text-primary" aria-hidden="true"></i>
              Administração
            </h1>
            <p className="text-muted mb-0">Gerencie as configurações e os recursos do sistema.</p>
          </div>
          <span className="badge badge-info px-3 py-2 mt-3 mt-md-0 bg-primary " style={{fontSize: "12px"}}>
            <i className="fas fa-user-shield mr-2"></i> Painel administrativo
          </span>
        </div>
      </section>

      <section className="content px-3 px-md-4 pt-3 pb-4">
        <div className="row">
          {CARTOES_ADMIN.map((cartao) => (
            <div className="col-12 col-sm-6 col-xl mb-3" key={cartao.secao}>
              <article className="card shadow-sm h-100" style={{border: "1px solid #e8edf2", borderTop: `4px solid ${cartao.cor}`, borderRadius: "12px"}}>
                <div className="card-body p-3 d-flex flex-column">
                  <div className="d-flex align-items-center mb-3">
                    <span className="d-flex align-items-center justify-content-center mr-3 flex-shrink-0" 
                      style={{width: "44px", height: "44px", borderRadius: "12px", backgroundColor: cartao.fundo, color: cartao.cor}}
                    >
                      <i className={`fas ${cartao.icone} mr-0`} style={{ fontSize: "18px" }} aria-hidden="true"></i>
                    </span>
                    <h6 className="font-weight-bold text-dark mb-0">{cartao.titulo}</h6>
                  </div>
                  <p className="text-muted small mb-3">{cartao.descricao}</p>
                  <button type="button" className="btn btn-sm mt-auto align-self-start" onClick={() => setSecaoAtiva(cartao.secao)}
                    style={{backgroundColor: cartao.cor, borderColor: cartao.cor, color: cartao.corTextoBotao, borderRadius: "7px"}}   
                  >
                    Acessar <i className="fas fa-arrow-right ml-1 mr-0" aria-hidden="true"></i>
                  </button>
                </div>
              </article>
            </div>
          ))}
        </div>

        <div className="card border-0 rounded-lg shadow-sm">
          <div className="card-header bg-white border-bottom px-4 py-3">
            <div className="d-flex align-items-center">
              <i className="fas fa-sliders-h mr-2 text-primary" style={{fontSize: "18px" }}></i>
              <h6 className="font-weight-bold text-dark mb-0">Central de administração</h6>
            </div>
          </div>
          <div className="card-body p-4">
            {secaoAtiva === null ? (
              <div className="d-flex flex-column align-items-center justify-content-center text-center py-5">
                <div className="d-flex align-items-center justify-content-center mb-3" style={{ width: "64px", height: "64px", 
                  backgroundColor: "rgba(23, 162, 184, 0.10)", borderRadius: "50%" }}>
                  <i className="fas fa-tools mr-0" style={{ color: "#17a2b8", fontSize: "27px" }}></i>
                </div>
                <h5 className="font-weight-bold text-dark mb-2">Área administrativa</h5>
                <p className="text-muted mb-0" style={{ maxWidth: "420px" }}>
                  Selecione uma das opções acima para acessar as funcionalidades administrativas do LabAcess.
                </p>
              </div>
            ) : secaoAtiva === "emails" ? (
              <EmailsAdmin />
            ) : secaoAtiva === "usuarios" ? (
              <UsuariosAdmin />
            ) : secaoAtiva === "users_service" ? (
              <UsuariosUsersServiceAdmin />
            ) : secaoAtiva === "configuracoes" ? (
              <ConfiguracoesAdmin />
            ) : (
              <>
                <div className="mb-4">
                  <h5 className="font-weight-bold text-dark mb-1">Atividade do sistema</h5>
                  <p className="text-muted mb-0">Ações realizadas nesta conta e ocorrências recentes.</p>
                </div>
                <div className="mb-4">
                  <LogsSistemaAdmin />
                </div>
                <div className="mb-4">
                  <ErrosRpaAdmin />
                </div>
                <ErrosProcessamentoAdmin />
              </>
            )}
          </div>
        </div>
      </section>
    </div>
    </div>
  );
}
