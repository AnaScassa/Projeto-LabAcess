import { useEffect, useState } from "react";
import {
  buscarAcessosIndevidos,
  type AcessoIndevido,
} from "../../services/acessoIndevido";
import { useApontamentoActions } from "../../hooks/useDesativamento";
import TableBody from "../style/TableBody";

export default function UsoIndevidoCartao() {
  const [acessosIndevidos, setAcessosIndevidos] = useState<AcessoIndevido[]>([]);
  const [loading, setLoading] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const { handleApontamento, handleApontamentoMultiple } = useApontamentoActions();

  useEffect(() => {
    let ativo = true;

    async function carregarAcessosIndevidos() {
      try {
        const dados = await buscarAcessosIndevidos();
        if (ativo) setAcessosIndevidos(dados);
      } catch (error) {
        console.error("Erro ao carregar acessos indevidos:", error);
        if (ativo) {
          setErro(error instanceof Error ? error.message : "Não foi possível carregar os acessos indevidos.");
        }
      } finally {
        if (ativo) setLoading(false);
      }
    }

    void carregarAcessosIndevidos();

    return () => {
      ativo = false;
    };
  }, []);

  const filteredApontamentos = acessosIndevidos.filter((acesso) => {
    const dataAcesso = new Date(acesso.data_acesso);
    const hoje = new Date();
    const trintaDiasAtras = new Date();
    trintaDiasAtras.setDate(hoje.getDate() - 30);

    return dataAcesso >= trintaDiasAtras;
  });

  const handleLimparTodos = () => {
    const ids = filteredApontamentos.map((acesso) => acesso.id);
    handleApontamentoMultiple(ids);
  };

  return (
        <div className="card border-0 border-top border-primary rounded-3 shadow-sm overflow-hidden m-0 d-flex flex-column" style={{ minHeight: "477px", maxHeight: "477px" }}>

          <div className="card-header bg-white border-bottom px-4 py-3">
            <div className="d-flex align-items-center justify-content-between gap-3">

              <div>
                <div className="d-flex align-items-center">
                  <i className="fas fa-exclamation-triangle text-danger me-2"></i>
                  <h5 className="mb-0 fw-semibold text-dark">Uso Indevido do Cartão</h5>
                </div>
                <small className="text-secondary">Ocorrências registradas nos últimos 30 dias</small>
              </div>

              <button onClick={handleLimparTodos} className="btn btn-outline-danger d-flex justify-content-center align-items-center flex-shrink-0"
                  style={{width: "36px", height: "36px", padding: 0}} title="Limpar todos os registros" disabled={filteredApontamentos.length === 0}>
                <i className="fas fa-trash m-0"></i>
              </button>

            </div>
          </div>

          <div className="card-body p-0 overflow-auto m-0" style={{ minHeight: 0, flex: 1 }}>
            {erro && (
              <div className="alert alert-danger m-4" role="alert">{erro}</div>
            )}
            <table className="table table-hover mb-0">
              <thead className="table-light sticky-top" style={{ zIndex: 1 }}>
                <tr>
                  <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold">Usuário</th>
                  <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold">Data</th>
                  <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold">Evento</th>
                  <th className="px-4 py-3 text-secondary small text-uppercase fw-semibold text-center" style={{ width: "70px" }}>Ação</th>
                </tr>
              </thead>

              <TableBody data={filteredApontamentos} colSpan={4} loading={loading}
                emptyMessage="Nenhuma ocorrência de uso indevido encontrada." renderRow={(acesso: AcessoIndevido) => {
                  const data = new Date(acesso.data_acesso);

                  return (
                    <tr key={acesso.id}>
                      <td className="px-4 py-3 align-middle">
                        <span className="fw-semibold text-dark">
                          {acesso.usuario__nome_usuario || acesso.usuario || "Não encontrado"}
                        </span>
                      </td>

                      <td className="px-4 py-3 align-middle text-nowrap">
                          <div className="d-flex flex-column">
                              <span className="text-dark">{data.toLocaleDateString("pt-BR")}</span>
                              <small className="text-secondary">
                                  {data.toLocaleTimeString("pt-BR",{hour: "2-digit", minute: "2-digit", second: "2-digit"})}
                              </small>
                            </div>
                      </td>

                      <td className="px-4 py-3 align-middle">
                          <span className="badge bg-danger-subtle text-danger-emphasis rounded-pill px-0 py-2">
                              <i className="fas fa-exclamation-circle me-1"></i>
                              {acesso.desc_evento}
                          </span>
                      </td>

                      <td className="px-4 py-3 align-middle text-center">
                          <button onClick={() => handleApontamento(acesso.id)} className="btn btn-outline-danger d-inline-flex justify-content-center align-items-center"
                              style={{width: "36px", height: "36px", padding: 0}} title="Excluir registro">
                              <i className="fas fa-trash m-0"></i>
                          </button>
                      </td>
                    </tr>

                  );
                }}
              />
            </table>
          </div>

          <div className="card-footer bg-light border-0 px-4 py-3">
            <span className="text-secondary small">
              <i className="fas fa-history me-2"></i>
              {filteredApontamentos.length}{" "}
              {filteredApontamentos.length === 1 ? "ocorrência registrada" : "ocorrências registradas"}{" "}
              nos últimos 30 dias
            </span>
          </div>

        </div>
  );
}