import { useState } from "react";
import Menu from "../components/style/Menu";
import EmailsAdmin from "../components/adm/EmailsAdmin";
import UsuariosAdmin from "../components/adm/UsuariosAdmin";
import UsuariosUsersServiceAdmin from "../components/adm/UsuariosUsersServiceAdmin";
import ConfiguracoesAdmin from "../components/adm/ConfiguracoesAdmin";
import ErrosRpaAdmin from "../components/adm/ErrosRpaAdmin";
import ErrosProcessamentoAdmin from "../components/adm/ErrosProcessamentoAdmin";
import { usePermissoes } from "../hooks/usePermissoes";

export default function Adm() {
  const [secaoAtiva, setSecaoAtiva] = useState<"usuarios" | "users_service" | "emails" | "configuracoes" | "logs" | null>(null);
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
          <div className="col-12 col-sm-6 col-xl mb-3">
            <div className="card border-0 rounded-lg shadow-sm h-100">
              <div className="card-body p-3 d-flex flex-column">
                <div className="d-flex align-items-center mb-2">
                  <div className="d-flex align-items-center justify-content-center mr-2 flex-shrink-0" style={{ width: "40px", height: "40px", 
                    backgroundColor: "rgba(23, 162, 184, 0.12)", borderRadius: "10px" }}>
                    <i className="fas fa-users mr-0" style={{ color: "#17a2b8", fontSize: "18px" }}></i>
                  </div>
                  <div>
                    <h6 className="font-weight-bold text-dark mb-1">Usuários SmartCard</h6>
                  </div>
                </div>
                <p className="text-muted small mb-2">Consulte e gerencie os usuários cadastrados no sistema.</p>
                <button type="button" className="btn btn-outline-info btn-sm mt-auto" style={{ borderColor: "#17a2b8" }} onClick={() => setSecaoAtiva("usuarios")}>
                  <i className="fas fa-arrow-right mr-0"></i> Acessar
                </button>
              </div>
            </div>
          </div>

          <div className="col-12 col-sm-6 col-xl mb-3">
            <div className="card border-0 rounded-lg shadow-sm h-100">
              <div className="card-body p-3 d-flex flex-column">
                <div className="d-flex align-items-center mb-2">
                  <div className="d-flex align-items-center justify-content-center mr-2 flex-shrink-0" style={{ width: "40px", height: "40px", 
                    backgroundColor: "rgba(0, 123, 255, 0.12)", borderRadius: "10px" }}>
                    <i className="fas fa-user-friends mr-0" style={{ color: "#007bff", fontSize: "18px" }}></i>
                  </div>
                  <div>
                    <h6 className="font-weight-bold text-dark mb-1">Usuarios Users_Service</h6>
                  </div>
                </div>
                <p className="text-muted small mb-2">Consulte a lista de usuários cadastrados no Users_Service.</p>
                <button type="button" className="btn btn-outline-primary btn-sm mt-auto" onClick={() => setSecaoAtiva("users_service")}>
                  <i className="fas fa-arrow-right mr-0"></i> Acessar
                </button>
              </div>
            </div>
          </div>

          <div className="col-12 col-sm-6 col-xl mb-3">
            <div className="card border-0 rounded-lg shadow-sm h-100">
              <div className="card-body p-3 d-flex flex-column">
                <div className="d-flex align-items-center mb-2">
                  <div className="d-flex align-items-center justify-content-center mr-2 flex-shrink-0" style={{ width: "40px", height: "40px", 
                    backgroundColor: "rgba(255, 193, 7, 0.15)", borderRadius: "10px" }}>
                    <i className="fas fa-envelope mr-0" style={{ color: "#d39e00", fontSize: "18px" }}></i>
                  </div>
                  <div>
                    <h6 className="font-weight-bold text-dark mb-1">E-mails</h6>
                  </div>
                </div>
                <p className="text-muted small mb-2">Gerencie os e-mails que recebem notificações do sistema.</p>
                <button type="button" className="btn btn-outline-warning btn-sm mt-auto" onClick={() => setSecaoAtiva("emails")}>
                  <i className="fas fa-arrow-right mr-0"></i> Acessar
                </button>
              </div>
            </div>
          </div>

          <div className="col-12 col-sm-6 col-xl mb-3">
            <div className="card border-0 rounded-lg shadow-sm h-100">
              <div className="card-body p-3 d-flex flex-column">
                <div className="d-flex align-items-center mb-2">
                  <div className="d-flex align-items-center justify-content-center mr-2 flex-shrink-0" style={{ width: "40px", height: "40px", 
                    backgroundColor: "rgba(40, 167, 69, 0.12)", borderRadius: "10px" }}>
                    <i className="fas fa-cogs mr-0" style={{ color: "#28a745", fontSize: "18px" }}></i>
                  </div>
                  <div>
                    <h6 className="font-weight-bold text-dark mb-1">Configurações</h6>
                  </div>
                </div>
                <p className="text-muted small mb-2">Consulte as opções de configuração e administração.</p>
                <button type="button" className="btn btn-outline-success btn-sm mt-auto" onClick={() => setSecaoAtiva("configuracoes")}>
                  <i className="fas fa-arrow-right mr-0"></i> Acessar
                </button>
              </div>
            </div>
          </div>

          <div className="col-12 col-sm-6 col-xl mb-3">
            <div className="card border-0 rounded-lg shadow-sm h-100">
              <div className="card-body p-3 d-flex flex-column">
                <div className="d-flex align-items-center mb-2">
                  <div className="d-flex align-items-center justify-content-center mr-2 flex-shrink-0"
                    style={{ width: "40px", height: "40px", backgroundColor: "rgba(220, 53, 69, 0.12)", borderRadius: "10px" }}
                  >
                    <i className="fas fa-clipboard-list mr-0" style={{ color: "#dc3545", fontSize: "18px" }} aria-hidden="true"></i>
                  </div>
                  <div>
                    <h6 className="font-weight-bold text-dark mb-1">Logs do sistema</h6>
                  </div>
                </div>
                <p className="text-muted small mb-2">Consulte os Logs de erros do RPA e do processamento.</p>
                <button type="button" className="btn btn-outline-danger btn-sm mt-auto" onClick={() => setSecaoAtiva("logs")}>
                  <i className="fas fa-arrow-right mr-0" aria-hidden="true"></i> Acessar
                </button>
              </div>
            </div>
          </div>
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
                  <h5 className="font-weight-bold text-dark mb-1">Logs do sistema</h5>
                  <p className="text-muted mb-0">Erros recentes do RPA e do processamento.</p>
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
