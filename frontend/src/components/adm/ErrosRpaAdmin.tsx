import { useCallback, useEffect, useState } from "react";
import { buscarErrosRpa, type ErroRpa } from "../../services/errosRpa";
import AdminLogCard from "./AdminLogCard";
import AdminLogPagination, { ADMIN_LOG_ROWS_PER_PAGE } from "./AdminLogPagination";

const INTERVALO_ERROS_MS = 15_000;

export default function ErrosRpaAdmin() {
  const [erros, setErros] = useState<ErroRpa[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [atualizando, setAtualizando] = useState(false);
  const [mensagemErro, setMensagemErro] = useState<string | null>(null);
  const [pagina, setPagina] = useState(0);

  const carregarErros = useCallback(async () => {
    setAtualizando(true);
    try {
      setErros(await buscarErrosRpa());
      setMensagemErro(null);
    } catch (error) {
      console.error("Erro ao carregar logs de erro do RPA:", error);
      setMensagemErro("Não foi possível carregar os erros do RPA.");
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
    <AdminLogCard title="Erros do RPA" description="Ocorrências recentes registradas pelo RPA" icon="fa-exclamation-triangle" 
      accentColor="#dc3545" accentBackground="rgba(220, 53, 69, 0.12)" count={carregando || mensagemErro ? null : erros.length} 
      countLabel="erro(s)" refreshing={atualizando} onRefresh={() => void carregarErros()} 
      footer="Atualização automática a cada 15 segundos."
      pagination={<AdminLogPagination currentPage={pagina} totalItems={erros.length} onPageChange={setPagina} />}
    >
        {mensagemErro ? (
          <div className="alert alert-danger m-4" role="alert">{mensagemErro}</div>
        ) : carregando ? (
          <div className="p-4 text-secondary d-flex align-items-center justify-content-center" role="status">
            <span className="spinner-border spinner-border-sm mr-2" role="status" aria-hidden="true"></span>
            Carregando erros do RPA...
          </div>
        ) : erros.length === 0 ? (
          <div className="text-center text-secondary px-4 py-5">
            <i className="far fa-check-circle mb-3" style={{ fontSize: "30px", color: "#28a745" }} aria-hidden="true"></i>
            <p className="font-weight-bold text-dark mb-1">Nenhum erro do RPA</p>
            <small>Não há ocorrências recentes para exibir.</small>
          </div>
        ) : (
          <div className="list-group list-group-flush">
            {errosVisiveis.map((erro) => (
              <article key={erro.id} className="list-group-item border-0 border-bottom px-4 py-3">
                <div className="d-flex flex-wrap justify-content-between align-items-center mb-2">
                  <span className="font-weight-bold text-dark">Erro #{erro.id}</span>
                  <time className="small text-muted" dateTime={erro.data}>
                    {new Date(erro.data).toLocaleString("pt-BR")}
                  </time>
                </div>
                <pre className="mb-0 text-dark" style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", fontFamily: "inherit" }}>
                  {erro.mensagem}
                </pre>
              </article>
            ))}
          </div>
        )}
    </AdminLogCard>
  );
}
