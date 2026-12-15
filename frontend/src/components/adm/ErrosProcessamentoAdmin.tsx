import { useCallback, useEffect, useState } from "react";
import {
  buscarErrosProcessamento,
  type ErroProcessamento,
} from "../../services/erroProcessamento";
import AdminLogCard from "./AdminLogCard";
import AdminLogPagination, { ADMIN_LOG_ROWS_PER_PAGE } from "./AdminLogPagination";

const INTERVALO_ERROS_MS = 15_000;

export default function ErrosProcessamentoAdmin() {
  const [erros, setErros] = useState<ErroProcessamento[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [atualizando, setAtualizando] = useState(false);
  const [mensagemErro, setMensagemErro] = useState<string | null>(null);
  const [pagina, setPagina] = useState(0);

  const carregarErros = useCallback(async () => {
    setAtualizando(true);
    try {
      setErros(await buscarErrosProcessamento());
      setMensagemErro(null);
    } catch (error) {
      console.error("Erro ao carregar logs de processamento:", error);
      setMensagemErro("Não foi possível carregar os erros de processamento.");
    } finally {
      setCarregando(false);
      setAtualizando(false);
    }
  }, []);

  useEffect(() => {
    void carregarErros();
    const intervalo = window.setInterval(() => void carregarErros(), INTERVALO_ERROS_MS);
    return () => window.clearInterval(intervalo);
  }, [carregarErros]);

  const errosVisiveis = erros.slice(
    pagina * ADMIN_LOG_ROWS_PER_PAGE,
    (pagina + 1) * ADMIN_LOG_ROWS_PER_PAGE,
  );

  return (
    <AdminLogCard title="Erros de processamento" description="Falhas recentes durante o processamento de arquivos" 
      icon="fa-exclamation-circle" accentColor="#d39e00" accentBackground="rgba(255, 193, 7, 0.16)" 
      count={carregando || mensagemErro ? null : erros.length} countLabel="erro(s)" refreshing={atualizando} 
      onRefresh={() => void carregarErros()} footer="Atualização automática a cada 15 segundos."
      pagination={<AdminLogPagination currentPage={pagina} totalItems={erros.length} onPageChange={setPagina} />}
    >
        {mensagemErro ? (
          <div className="alert alert-danger m-4" role="alert">{mensagemErro}</div>
        ) : carregando ? (
          <div className="p-4 text-secondary d-flex align-items-center justify-content-center" role="status">
            <span className="spinner-border spinner-border-sm mr-2" role="status" aria-hidden="true"></span>
            Carregando erros de processamento...
          </div>
        ) : erros.length === 0 ? (
          <div className="text-center text-secondary px-4 py-5">
            <i className="far fa-check-circle mb-3" style={{ fontSize: "30px", color: "#28a745" }} aria-hidden="true"></i>
            <p className="font-weight-bold text-dark mb-1">Nenhum erro de processamento</p>
            <small>Não há ocorrências recentes para exibir.</small>
          </div>
        ) : (
          <div className="list-group list-group-flush">
            {errosVisiveis.map((erro) => (
              <article key={erro.id} className="list-group-item border-0 border-bottom px-4 py-3">
                <div className="d-flex flex-wrap justify-content-between align-items-center">
                  <span className="font-weight-bold text-dark">Processamento #{erro.id}</span>
                  <span className="badge badge-warning">{erro.status}</span>
                </div>
                <div className="small text-secondary mt-2">
                  <span className="mr-3">Usuário: {erro.user ?? "Não informado"}</span>
                  <span>Tarefa: {erro.task_name || "Não informada"}</span>
                </div>
                <small className="d-block text-muted mt-2">
                  Atualizado em:{" "}
                  <time dateTime={erro.atualizado_em}>
                    {new Date(erro.atualizado_em).toLocaleString("pt-BR")}
                  </time>
                </small>
              </article>
            ))}
          </div>
        )}
    </AdminLogCard>
  );
}
